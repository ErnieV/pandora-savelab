// SPDX-License-Identifier: GPL-3.0-or-later
// Independent headless CLI for the adapted WillowTree parser.
using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using WillowTree;

internal static class Program
{
    private const int MaxSaveBytes = 16 * 1024 * 1024;
    private static readonly JsonSerializerOptions JsonOptions = new() { WriteIndented = true };

    private static int Main(string[] args)
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        try
        {
            if (args.Length == 1 && args[0] == "self-test")
            {
                SelfTest();
                return 0;
            }
            if (args.Length == 1 && args[0] == "gear-self-test")
            {
                Print(new { passed = GearTextCodec.SelfTest(), scope = "synthetic text exchange only", nativeItemVerified = false });
                return 0;
            }
            if (args.Length == 3 && (args[0] == "gear-decode" || args[0] == "gear-encode"))
            {
                Print(GearTextCodec.Run(args[0], args[1], args[2]));
                return 0;
            }
            if (args.Length != 2 || (args[0] != "inspect" && args[0] != "roundtrip"))
            {
                Console.Error.WriteLine("Usage: WillowTree.Headless inspect|roundtrip <raw-wsg-file> | self-test | gear-decode|gear-encode <format> <kind> (stdin) | gear-self-test");
                return 2;
            }
            using var file = new FileStream(args[1], FileMode.Open, FileAccess.Read, FileShare.Read);
            if (file.Length < 7 || file.Length > MaxSaveBytes)
                throw new InvalidDataException("Raw WSG size outside supported research limits.");
            byte[] data = new byte[checked((int)file.Length)];
            file.ReadExactly(data);
            var parsed = Parse(data);
            if (args[0] == "inspect")
            {
                Print(new
                {
                    schemaVersion = 1, parser = "WillowTreeBLDEnhanced-headless-research", 
                    revision = parsed.RevisionNumber, version = parsed.VersionNumber,
                    byteOrder = parsed.EndianWsg.ToString(), platformConfirmed = false,
                    character = new { name = parsed.CharacterName, @class = parsed.Class,
                        level = parsed.Level, experience = parsed.Experience, skillPoints = parsed.SkillPoints,
                        cash = parsed.Cash, backpackSize = parsed.BackpackSize, equipSlots = parsed.EquipSlots },
                    weapons = parsed.Weapons.Select(w => new { parts = w.Strings, values = w.GetValues(),
                        level = w.Level, quality = w.Quality, equippedSlot = w.EquipedSlot, ammo = w.Ammo }),
                    items = parsed.Items.Select(i => new { parts = i.Strings, values = i.GetValues(),
                        level = i.Level, quality = i.Quality, equippedSlot = i.EquipedSlot, quantity = i.Quantity }),
                    bank = parsed.Dlc.BankInventory.Select(b => new { type = b.TypeId, parts = b.Strings, values = b.GetValues(),
                        level = b.Level, quality = b.Quality, quantity = b.Quantity }),
                    containsRawSections = parsed.ContainsRawData, repairRequired = parsed.RequiredRepair,
                    sourceSha256 = Hash(data), restorationVerified = false
                });
                return 0;
            }
            byte[] serialized = parsed.WriteWsg();
            bool identical = data.AsSpan().SequenceEqual(serialized);
            Print(new { schemaVersion = 1, identical, originalBytes = data.Length, serializedBytes = serialized.Length,
                originalSha256 = Hash(data), serializedSha256 = Hash(serialized), restorationVerified = false });
            // No output save is written. Fail closed if serialization differs.
            return identical ? 0 : 1;
        }
        catch (Exception ex) when (ex is InvalidDataException or IOException or ArgumentException or FormatException or OverflowException or InvalidOperationException or IndexOutOfRangeException or JsonException or KeyNotFoundException)
        {
            Console.Error.WriteLine("WSG inspection failed: " + ex.GetType().Name);
            return 2;
        }
    }

    private static WillowSaveGame Parse(byte[] data)
    {
        if (data.Length < 7 || data.Length > MaxSaveBytes ||
            !data.AsSpan(0, 3).SequenceEqual("WSG"u8))
            throw new InvalidDataException("Expected raw WSG payload.");
        using var stream = new MemoryStream(data, writable: false);
        var save = new WillowSaveGame { AutoRepair = false };
        save.ReadWsg(stream);
        if (save.RequiredRepair || stream.Position != stream.Length)
            throw new InvalidDataException("Incomplete or repaired parse.");
        return save;
    }

    private static string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    private static void Print(object value) => Console.WriteLine(JsonSerializer.Serialize(value, JsonOptions));

    // Independent synthetic format fixture. These strings are placeholders, not actual game data.
    private static byte[] Fixture(bool bigEndian, bool enhanced)
    {
        using var stream = new MemoryStream();
        using var writer = new BinaryWriter(stream, Encoding.ASCII, leaveOpen: true);
        void Number(int value)
        {
            Span<byte> bytes = stackalloc byte[4];
            if (bigEndian) BinaryPrimitives.WriteInt32BigEndian(bytes, value);
            else BinaryPrimitives.WriteInt32LittleEndian(bytes, value);
            writer.Write(bytes);
        }
        void Short(short value)
        {
            Span<byte> bytes = stackalloc byte[2];
            if (bigEndian) BinaryPrimitives.WriteInt16BigEndian(bytes, value);
            else BinaryPrimitives.WriteInt16LittleEndian(bytes, value);
            writer.Write(bytes);
        }
        void String(string value)
        {
            if (value.Length == 0) { Number(0); return; }
            var bytes = Encoding.ASCII.GetBytes(value);
            Number(bytes.Length + 1);
            writer.Write(bytes);
            writer.Write((byte)0);
        }
        void Gear(int partCount)
        {
            for (int i = 0; i < partCount; i++) String("Synthetic.Part" + i);
            Number(7); Number((12 << 16) | 3); Number(0);
            if (enhanced) { Number(0); Number(1); }
        }
        writer.Write("WSG"u8);
        Number(2);
        writer.Write("PLYR"u8);
        Number(enhanced ? 0x27 : 0x26);
        String("Synthetic.Class");
        Number(12); Number(42); Number(2); Number(0); Number(1200); Number(0);
        Number(0); // skills
        for (int i = 0; i < 4; i++) Number(0); // vehicles
        Number(0); // ammo pools
        Number(1); Gear(9); // item backpack
        Number(12); Number(4); // backpack/equip
        Number(1); Gear(14); // weapons
        Number(10); Number(0); Number(2); Short(0); // challenge block
        Number(0); String(""); // locations
        for (int i = 0; i < 8; i++) Number(0); // save info
        Number(0); // quests
        Number(0); String(""); String("Synthetic");
        for (int i = 0; i < 4; i++) Number(0); // colors/head
        if (enhanced) writer.Write(new byte[85]); // unknown enhancement bytes
        Number(0); Number(0); Number(0); // promos, notification, echo lists
        Number(0); // DLC block
        if (enhanced) writer.Write(new byte[] { 0, 7, 0 }); // unknown tail
        writer.Flush();
        return stream.ToArray();
    }

    private static void SelfTest()
    {
        int cases = 0;
        foreach (bool big in new[] { false, true })
        foreach (bool enhanced in new[] { false, true })
        {
            byte[] sample = Fixture(big, enhanced);
            var s = Parse(sample);
            if (s.CharacterName != "Synthetic" || s.Level != 12 || s.Cash != 1200 ||
                s.Weapons.Count != 1 || s.Items.Count != 1 || s.Weapons[0].Level != 12 ||
                s.Weapons[0].Quality != 3 || s.Weapons[0].Strings.Count != 14 ||
                s.EndianWsg != (big ? ByteOrder.BigEndian : ByteOrder.LittleEndian))
                throw new InvalidDataException("Synthetic inventory fixture mismatch.");
            if (!sample.AsSpan().SequenceEqual(s.WriteWsg()))
                throw new InvalidDataException("Synthetic round-trip drift.");
            cases++;
        }
        foreach (var sample in new[] { new byte[] { 1, 2, 3 }, Fixture(false, false)[..12] })
        {
            try { Parse(sample); }
            catch (Exception ex) when (ex is InvalidDataException or IOException or ArgumentException or FormatException) { cases++; continue; }
            throw new InvalidDataException("Malformed fixture was accepted.");
        }
        Print(new { passed = cases, scope = "synthetic raw WSG only", consoleCompatibilityVerified = false });
    }
}
