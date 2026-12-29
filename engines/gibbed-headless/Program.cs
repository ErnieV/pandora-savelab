// SPDX-License-Identifier: MIT
// Pandora-authored adapter. No Gibbed source, dependencies or asset tables embedded.
using System.Buffers.Binary;
using System.Collections;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;

internal static class Program
{
    const string Bl2Revision = "e7afdaf45265024725d55d9d19dfee5ce077ff2b";
    const string TpsRevision = "9be5c2d368ffee0ac9d7034c393700cc7a71a3ae";
    private static (string Namespace, string Identity, string Revision) Backend(string game) => game switch
    {
        "bl2" => ("Gibbed.Borderlands2", "gibbed-bl2", Bl2Revision),
        "tps" => ("Gibbed.BorderlandsOz", "gibbed-tps", TpsRevision),
        _ => throw new ArgumentException("Unsupported game namespace.")
    };
    const int MaxBytes = 16 * 1024 * 1024;
    private static string Hash(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    private static object? Prop(object? item, string name) =>
        item == null ? null : item.GetType().GetProperty(name)?.GetValue(item);
    private static object Require(object? item, string name) =>
        Prop(item, name) ?? throw new InvalidDataException("Missing native property: " + name);
    private static IEnumerable<object> List(object item, string name) =>
        ((IEnumerable)Require(item, name)).Cast<object>();
    private static object? Scalar(object? value) =>
        value is string or int or uint or long or bool ? value : null;

    private static void Preflight(byte[] data)
    {
        if (data.Length < 25 || data.Length > MaxBytes)
            throw new InvalidDataException("Unsupported native size.");
        if (!SHA1.HashData(data.AsSpan(20)).AsSpan().SequenceEqual(data.AsSpan(0,20)))
            throw new InvalidDataException("Invalid outer checksum.");
        uint size = BinaryPrimitives.ReadUInt32BigEndian(data.AsSpan(20,4));
        if (size == 0 || size > MaxBytes)
            throw new InvalidDataException("Unsupported decompressed size.");
    }

    private static object Record(object item, string nativeCollection, int index, bool packed)
    {
        var attrs = new Dictionary<string, object?> {
            ["rawGrade"] = Scalar(Prop(item, "ManufacturerGradeIndex")),
            ["manufacturer"] = Scalar(Prop(item, "Manufacturer"))
        };
        var parts = new List<object>();
        foreach (var key in new[] {"Balance","Type","BodyPart","GripPart","BarrelPart","SightPart",
            "StockPart","ElementalPart","Accessory1Part","Accessory2Part","MaterialPart","PrefixPart",
            "TitlePart","AlphaPart","BetaPart","GammaPart","DeltaPart","EpsilonPart","ZetaPart","EtaPart","ThetaPart"})
            if (Prop(item,key) is string s && s.Length > 0) parts.Add(new {label=key,reference=s});
        var serial = Prop(item,"InventorySerialNumber") as byte[];
        if (packed && serial == null) throw new InvalidDataException("Missing packed serial.");
        return new { nativeIndex=index, nativeCollection, name=Prop(item,"Balance") as string ??
            (packed ? "Opaque packed record " : "Native record ") + (index + 1),
            parts, attributes=attrs, serialDecoded=!packed, partsDecoded=!packed,
            serialSha256=serial == null ? null : Hash(serial) };
    }

    private static void Project(object native, Dictionary<string,object?> envelope)
    {
        object save = Require(native,"SaveGame");
        envelope["character"]=new Dictionary<string,object?> {
            ["name"]=Scalar(Prop(save,"Name")), ["class"]=Scalar(Prop(save,"PlayerClass")),
            ["level"]=Scalar(Prop(save,"ExpLevel")), ["experience"]=Scalar(Prop(save,"ExpPoints")),
            ["skillPoints"]=Scalar(Prop(save,"GeneralSkillPoints")), ["opLevel"]=Scalar(Prop(save,"LastOverpowerChoice")),
            ["backpackSize"]=Scalar(Prop(Prop(save,"InventorySlotData"),"InventorySlotMax"))
        };
        // Packed and legacy records coexist. Keep original collection/index
        // identities; do not pretend packed serials are decoded weapons.
        var containers=new Dictionary<string,List<object>> {["weapons"]=new(),["items"]=new(),["bank"]=new()};
        foreach(var (group,collection,packed) in new[]{
            ("weapons","WeaponData",false),("weapons","PackedWeaponData",true),
            ("items","ItemData",false),("items","PackedItemData",true),("bank","BankSlots",true)})
        {
            int index=0;
            foreach(var item in List(save,collection))
                containers[group].Add(Record(item,collection,index++,packed));
        }
        envelope["containers"]=containers;
    }

    private sealed class SyntheticSave
    {
        public string Name { get; } = "Synthetic";
        public List<object> WeaponData { get; } = new() { new { Balance = "Synthetic.Legacy" } };
        public List<object> PackedWeaponData { get; } = new() { new { InventorySerialNumber = new byte[] {1,2,3} } };
        public List<object> ItemData { get; } = new();
        public List<object> PackedItemData { get; } = new();
        public List<object> BankSlots { get; } = new() { new { InventorySerialNumber = new byte[] {4,5} } };
    }

    private static void SelfTest()
    {
        if (Backend("tps").Namespace == Backend("bl2").Namespace ||
            Backend("tps").Revision == Backend("bl2").Revision)
            throw new InvalidDataException("Game namespaces must be separate.");
        var envelope = new Dictionary<string,object?>();
        Project(new { SaveGame = new SyntheticSave() }, envelope);
        using var report = JsonDocument.Parse(JsonSerializer.Serialize(envelope));
        var weapons = report.RootElement.GetProperty("containers").GetProperty("weapons");
        var bank = report.RootElement.GetProperty("containers").GetProperty("bank");
        if (weapons.GetArrayLength() != 2 || bank.GetArrayLength() != 1 ||
            weapons[0].GetProperty("nativeCollection").GetString() != "WeaponData" ||
            weapons[1].GetProperty("nativeCollection").GetString() != "PackedWeaponData" ||
            weapons[1].GetProperty("nativeIndex").GetInt32() != 0 ||
            weapons[1].GetProperty("serialDecoded").GetBoolean() ||
            bank[0].GetProperty("serialSha256").GetString() != Hash(new byte[]{4,5}))
            throw new InvalidDataException("Synthetic collection projection mismatch.");
        byte[] shell = new byte[25];
        BinaryPrimitives.WriteUInt32BigEndian(shell.AsSpan(20,4), 1);
        SHA1.HashData(shell.AsSpan(20)).CopyTo(shell,0);
        Preflight(shell); // intentionally NOT a real compressed native save
        shell[24] ^= 1;
        try { Preflight(shell); }
        catch (InvalidDataException)
        {
            Console.WriteLine(JsonSerializer.Serialize(new { passed = true, scope = "synthetic reflection and checksum only", nativeLibraryVerified = false }));
            return;
        }
        throw new InvalidDataException("Corrupted synthetic envelope accepted.");
    }

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length == 1 && args[0] == "self-test")
            {
                SelfTest();
                return 0;
            }
            string game = args.Length == 5 && args[0] == "tps" ? "tps" : "bl2";
            if (game == "tps") args = args[1..];
            var backend = Backend(game);
            if (args.Length != 4 || args[0] is not ("inspect" or "roundtrip") ||
                args[1] is not ("PC" or "X360"))
                throw new ArgumentException("Usage: [tps] inspect|roundtrip PC|X360 save local-library-directory | self-test");
            using var input = File.OpenRead(args[2]);
            if (input.Length > MaxBytes) throw new InvalidDataException("Too large.");
            byte[] data = new byte[checked((int)input.Length)];
            input.ReadExactly(data);
            Preflight(data);
            string directory = Path.GetFullPath(args[3]);
            // Libraries are available only from the user's explicitly configured, reviewed local port.
            AssemblyLoadContext.Default.Resolving += (_, n) =>
            {
                string p = Path.Combine(directory, n.Name + ".dll");
                return File.Exists(p) ? AssemblyLoadContext.Default.LoadFromAssemblyPath(p) : null;
            };
            var assembly = AssemblyLoadContext.Default.LoadFromAssemblyPath(
                Path.Combine(directory,backend.Namespace + ".FileFormats.dll"));
            var type = assembly.GetType(backend.Namespace + ".FileFormats.SaveFile", true)!;
            var deserialize = type.GetMethods(BindingFlags.Public|BindingFlags.Static)
                .Single(m => m.Name=="Deserialize" && m.GetParameters().Length==3);
            var parameters = deserialize.GetParameters();
            object platform = Enum.Parse(parameters[1].ParameterType,args[1]);
            object settings = Enum.Parse(parameters[2].ParameterType,"None");
            using var stream = new MemoryStream(data, writable:false);
            object native = deserialize.Invoke(null,new object[]{stream,platform,settings})
                ?? throw new InvalidDataException("No parsed save.");
            var envelope = new Dictionary<string,object?> {
                ["schemaVersion"]=1, ["engine"]=backend.Identity, ["engineRevision"]=backend.Revision,
                ["sourceSha256"]=Hash(data), ["documentKind"]="character", ["platformConfirmed"]=false,
                ["selectedPlatform"]=args[1]
            };
            if (args[0]=="roundtrip")
            {
                using var output=new MemoryStream();
                type.GetMethod("Serialize",new[]{typeof(Stream)})!.Invoke(native,new object[]{output});
                byte[] encoded=output.ToArray();
                bool identical=data.AsSpan().SequenceEqual(encoded);
                envelope["identical"]=identical;
                envelope["originalBytes"]=data.Length;
                envelope["serializedBytes"]=encoded.Length;
                envelope["serializedSha256"]=Hash(encoded);
                Console.WriteLine(JsonSerializer.Serialize(envelope));
                return identical ? 0 : 1;
            }
            Project(native, envelope);
            Console.WriteLine(JsonSerializer.Serialize(envelope));
            return 0;
        }
        catch(Exception ex)
        {
            Console.Error.WriteLine("Gibbed parser or local library load failed: "+ex.GetType().Name);
            return 2;
        }
    }
}
