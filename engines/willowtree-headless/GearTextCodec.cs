// SPDX-License-Identifier: GPL-3.0-or-later
// Strict exchange-format reader/writer based on the pinned WillowTree
// ucGears.ExportToTextGear and InventoryEntry.ImportFromText format evidence.
// No UI, native save changes, asset resolution, or automatic conversion.
using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

internal static class GearTextCodec
{
    internal const int MaxInput = 65536;
    internal const string Revision = "8382be2368de2fc7119707d7ae5e856965912eee";
    private static readonly UTF8Encoding Utf8 = new(false, true);
    private static readonly Regex Integer = new(@"\A-?(0|[1-9][0-9]*)\z", RegexOptions.CultureInvariant);

    private static int PartCount(string kind) => kind switch
    {
        "weapon" => 14,
        "item" => 9,
        _ => throw new InvalidDataException("Unknown gear kind.")
    };

    private static int ValueCount(string format) => format switch
    {
        "willowtree-bl1-text-v4" => 4,
        "willowtree-bl1-text-v6" => 6,
        _ => throw new InvalidDataException("Unknown text namespace.")
    };

    private static void Validate(string format, string kind, string[] parts, int[] values)
    {
        if (parts.Length != PartCount(kind) || values.Length != ValueCount(format))
            throw new InvalidDataException("Unexpected part/value count.");
        foreach (string part in parts)
        {
            // Empty lines and None are preserved, not repaired. Pure numeric
            // parts are ambiguous to the upstream first-integer scanner.
            if (part is null || Utf8.GetByteCount(part) > 1024 ||
                part.Any(char.IsControl) ||
                int.TryParse(part, NumberStyles.Integer, CultureInfo.InvariantCulture, out _))
                throw new InvalidDataException("Invalid or ambiguous part line.");
        }
        // Raw signed halves of the native packed word, NOT game limits.
        if (values[1] < short.MinValue || values[1] > short.MaxValue ||
            values[3] < short.MinValue || values[3] > short.MaxValue)
            throw new InvalidDataException("Raw packed halves outside signed 16-bit range.");
        if (values.Length == 6 && (values[4] is not (0 or 1) || values[5] is not (0 or 1)))
            throw new InvalidDataException("Unsupported enhanced flags.");
    }

    internal static (string[] Parts, int[] Values) Decode(string format, string kind, string text)
    {
        int n = PartCount(kind), v = ValueCount(format);
        if (Utf8.GetByteCount(text) > MaxInput || text.StartsWith('\uFEFF'))
            throw new InvalidDataException("Unsupported text size or BOM.");
        // Accept consistent CRLF or LF, optional single terminating newline.
        bool crlf = text.Contains("\r\n", StringComparison.Ordinal);
        string normalized = text.Replace("\r\n", "\n", StringComparison.Ordinal);
        if (normalized.Contains('\r') || (crlf && text.Replace("\r\n", "", StringComparison.Ordinal).Contains('\n')))
            throw new InvalidDataException("Mixed or unsupported line endings.");
        if (normalized.EndsWith('\n')) normalized = normalized[..^1];
        string[] lines = normalized.Split('\n');
        if (lines.Length != n + v) throw new InvalidDataException("Unexpected text line count.");
        int[] values = new int[v];
        for (int i = 0; i < v; i++)
            if (!Integer.IsMatch(lines[n+i]) || lines[n+i] == "-0" ||
                !int.TryParse(lines[n+i], NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out values[i]))
                throw new InvalidDataException("Non-canonical or invalid integer.");
        string[] parts = lines[..n];
        Validate(format, kind, parts, values);
        return (parts, values);
    }

    internal static string Encode(string format, string kind, string[] parts, int[] values)
    {
        Validate(format, kind, parts, values);
        return string.Join("\r\n", parts.Concat(values.Select(v => v.ToString(CultureInfo.InvariantCulture)))) + "\r\n";
    }

    internal static string ReadInput()
    {
        using var stream = Console.OpenStandardInput();
        using var buffer = new MemoryStream();
        byte[] chunk = new byte[4096];
        int n;
        while ((n = stream.Read(chunk, 0, chunk.Length)) > 0)
        {
            if (buffer.Length + n > MaxInput) throw new InvalidDataException("Gear input too large.");
            buffer.Write(chunk, 0, n);
        }
        return Utf8.GetString(buffer.ToArray());
    }

    internal static object Run(string action, string format, string kind)
    {
        string input = ReadInput();
        string[] parts;
        int[] values;
        if (action == "gear-decode")
            (parts, values) = Decode(format, kind, input);
        else if (action == "gear-encode")
        {
            using var json = JsonDocument.Parse(input);
            var root = json.RootElement;
            if (root.ValueKind != JsonValueKind.Object ||
                !root.EnumerateObject().Select(p => p.Name).OrderBy(n => n).SequenceEqual(new[] {"parts","values"}))
                throw new InvalidDataException("Expected only parts and values.");
            parts = root.GetProperty("parts").EnumerateArray().Select(p => p.GetString()).ToArray();
            values = root.GetProperty("values").EnumerateArray().Select(p => p.GetInt32()).ToArray();
        }
        else throw new InvalidDataException("Unsupported exchange operation.");
        string canonical = Encode(format, kind, parts, values);
        var decoded = Decode(format, kind, canonical);
        if (!decoded.Parts.SequenceEqual(parts) || !decoded.Values.SequenceEqual(values))
            throw new InvalidDataException("Exchange roundtrip drift.");
        return new { schemaVersion = 1, game = "bl1", engine = "willowtree-headless",
            upstreamRevision = Revision, format, kind, parts, values, canonicalCode = canonical,
            canonicalRoundtrip = true, nativeItemVerified = false, compatibilityVerified = false,
            executable = false };
    }

    internal static int SelfTest()
    {
        int cases = 0;
        foreach (string format in new[] {"willowtree-bl1-text-v4", "willowtree-bl1-text-v6"})
        foreach (string kind in new[] {"weapon","item"})
        {
            string[] parts = Enumerable.Range(0, PartCount(kind)).Select(i => "Synthetic.Part" + i).ToArray();
            parts[2] = "";
            parts[3] = "None";
            int[] values = ValueCount(format) == 4 ? new[] {7,-32768,2,32767} : new[] {7,-32768,2,32767,1,0};
            string expected = string.Join("\r\n", parts) + "\r\n7\r\n-32768\r\n2\r\n32767\r\n" +
                (values.Length == 6 ? "1\r\n0\r\n" : "");
            if (Encode(format,kind,parts,values) != expected) throw new InvalidDataException("Exchange fixture mismatch.");
            foreach (string text in new[] {expected, expected.Replace("\r\n","\n"), expected[..^2]})
            {
                var decoded = Decode(format,kind,text);
                if (!decoded.Parts.SequenceEqual(parts) || !decoded.Values.SequenceEqual(values))
                    throw new InvalidDataException("Exchange fixture lost data.");
                cases++;
            }
            foreach (string invalid in new[] {expected+"\r\n",expected.Replace("-32768","-32769"),expected.Replace("32767","32768"),
                expected.Replace("Synthetic.Part0","123"),expected.Replace("\r\n","\r"),expected.Replace("\r\n7\r\n","\r\n07\r\n"),
                expected.Replace("\r\n7\r\n","\n7\r\n")})
            {
                try { Decode(format,kind,invalid); }
                catch (InvalidDataException) { cases++; continue; }
                throw new InvalidDataException("Invalid exchange fixture accepted.");
            }
            try { Decode(format,kind == "weapon" ? "item" : "weapon",expected); }
            catch (InvalidDataException) { cases++; continue; }
            throw new InvalidDataException("Mixed item kind accepted.");
        }
        return cases;
    }
}
