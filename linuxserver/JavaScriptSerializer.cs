using System;
using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using System.Globalization;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;

// Mono's own JavaScriptSerializer can't read the server's saves ("Deserializing list type 'RuntimeType' not supported"): a player would have started over.
// So the Linux server has this one, which reads and writes as Windows' does: same names, same order, same numbers, same text. Checked against it with
// linuxserver/test (every shape a save has, and real saves). Added 2026-12-31.
namespace System.Web.Script.Serialization
{
    [AttributeUsage(AttributeTargets.Property | AttributeTargets.Field)]
    public sealed class ScriptIgnoreAttribute : Attribute { public bool ApplyToOverrides { get; set; } }

    public sealed class JavaScriptSerializer
    {
        public int MaxJsonLength { get; set; } = 2097152;
        public int RecursionLimit { get; set; } = 100;

        const long Epoch = 621355968000000000;
        static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        // ---------------- writing ----------------
        public string Serialize(object o) { var sb = new StringBuilder(); Serialize(o, sb); return sb.ToString(); }

        public void Serialize(object o, StringBuilder sb)
        {
            Write(o, sb, 0, new Stack<object>());
            if (sb.Length > MaxJsonLength) throw new InvalidOperationException("The JSON is longer than MaxJsonLength.");
        }

        void Write(object o, StringBuilder sb, int depth, Stack<object> inUse)
        {
            if (++depth > RecursionLimit) throw new ArgumentException("RecursionLimit exceeded.");
            switch (o)
            {
                case null: case DBNull _: sb.Append("null"); return;
                case string s: Quote(s, sb); return;
                case char c: if (c == '\0') sb.Append("null"); else Quote(c.ToString(), sb); return;
                case bool b: sb.Append(b ? "true" : "false"); return;
                case DateTime d: Date(d, sb); return;
                case DateTimeOffset d: Date(d.UtcDateTime, sb); return;
                case Guid g: sb.Append('"').Append(g.ToString()).Append('"'); return;
                case Uri u: sb.Append('"').Append(u.GetComponents(UriComponents.SerializationInfoString, UriFormat.UriEscaped)).Append('"'); return;
                case Enum e:
                    var under = Enum.GetUnderlyingType(e.GetType());
                    if (under == typeof(long) || under == typeof(ulong)) throw new InvalidOperationException("Enums of long are not supported.");
                    sb.Append(e.ToString("D")); return;
                case double d: sb.Append(d.ToString("r", Inv)); return;
                case float f: sb.Append(f.ToString("r", Inv)); return;
            }
            var type = o.GetType();
            if (type.IsPrimitive || o is decimal) { sb.Append(((IConvertible)o).ToString(Inv)); return; }
            foreach (var x in inUse) if (ReferenceEquals(x, o)) throw new InvalidOperationException("A circular reference was detected while serializing an object of type '" + type.FullName + "'.");
            inUse.Push(o);
            try
            {
                if (o is IDictionary map)
                {
                    sb.Append('{'); bool first = true;
                    foreach (DictionaryEntry e in map)
                    {
                        if (!(e.Key is string key)) throw new ArgumentException("Type '" + map.GetType().FullName + "' is not supported for serialization of a dictionary, keys must be strings.");
                        if (!first) sb.Append(','); first = false;
                        Quote(key, sb); sb.Append(':'); Write(e.Value, sb, depth, inUse);
                    }
                    sb.Append('}');
                }
                else if (o is IEnumerable list)
                {
                    sb.Append('['); bool first = true;
                    foreach (var x in list) { if (!first) sb.Append(','); first = false; Write(x, sb, depth, inUse); }
                    sb.Append(']');
                }
                else
                {
                    sb.Append('{'); bool first = true;
                    foreach (var m in MembersOf(type))
                    {
                        if (!first) sb.Append(','); first = false;
                        Quote(m.Name, sb); sb.Append(':');
                        Write(m is FieldInfo f ? f.GetValue(o) : ((PropertyInfo)m).GetValue(o, null), sb, depth, inUse);
                    }
                    sb.Append('}');
                }
            }
            finally { inUse.Pop(); }
        }

        static readonly Dictionary<Type, List<MemberInfo>> members = new Dictionary<Type, List<MemberInfo>>();

        /// <summary>What of a type is written: its public fields, then its readable public properties.</summary>
        static List<MemberInfo> MembersOf(Type type)
        {
            lock (members)
            {
                if (members.TryGetValue(type, out var list)) return list;
                list = new List<MemberInfo>();
                foreach (var f in type.GetFields(BindingFlags.Public | BindingFlags.Instance)) if (!f.IsDefined(typeof(ScriptIgnoreAttribute), true)) list.Add(f);
                foreach (var p in type.GetProperties(BindingFlags.Public | BindingFlags.Instance))
                    if (!p.IsDefined(typeof(ScriptIgnoreAttribute), true) && p.GetGetMethod() != null && p.GetGetMethod().GetParameters().Length == 0) list.Add(p);
                return members[type] = list;
            }
        }

        static void Date(DateTime d, StringBuilder sb) => sb.Append("\"\\/Date(").Append(((d.ToUniversalTime().Ticks - Epoch) / 10000).ToString(Inv)).Append(")\\/\"");

        static void Quote(string s, StringBuilder sb)
        {
            sb.Append('"');
            foreach (char c in s)
                switch (c)
                {
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    default:
                        if (c < 0x20 || c == '\'' || c == '<' || c == '>' || c == '&' || c == '\u0085' || c == '\u2028' || c == '\u2029') sb.Append("\\u").Append(((int)c).ToString("x4", Inv));
                        else sb.Append(c);
                        break;
                }
            sb.Append('"');
        }

        // ---------------- reading ----------------
        public T Deserialize<T>(string input) => (T)Convert(Read(input), typeof(T));
        public object Deserialize(string input, Type type) => Convert(Read(input), type);
        public object DeserializeObject(string input) => Convert(Read(input), null);
        public T ConvertToType<T>(object o) => (T)Convert(o, typeof(T));

        object Read(string input)
        {
            if (input == null) throw new ArgumentNullException(nameof(input));
            if (input.Length > MaxJsonLength) throw new ArgumentException("The JSON is longer than MaxJsonLength.", nameof(input));
            return new Reader(input, RecursionLimit).All();
        }

        sealed class Reader
        {
            static readonly Regex date = new Regex(@"\G""\\/Date\((?<ticks>-?[0-9]+)(?:[a-zA-Z]|(?:\+|-)[0-9]{4})?\)\\/""", RegexOptions.Compiled);
            readonly string s; readonly int limit; int at;
            public Reader(string s, int limit) { this.s = s; this.limit = limit; }

            Exception Bad(string what) => new ArgumentException(what + " (" + at + "): " + (s.Length > 200 ? s.Substring(Math.Max(0, Math.Min(at, s.Length) - 60), Math.Min(120, s.Length - Math.Max(0, Math.Min(at, s.Length) - 60))) : s));
            char Next() { while (at < s.Length && char.IsWhiteSpace(s[at])) at++; return at < s.Length ? s[at] : '\0'; }

            public object All()
            {
                var o = Value(0);
                if (Next() != '\0' || at < s.Length) throw Bad("Invalid JSON primitive");
                return o;
            }

            object Value(int depth)
            {
                if (++depth > limit) throw new ArgumentException("RecursionLimit exceeded.");
                char c = Next();
                if (c == '\0') return null;
                if (c == '{') return Map(depth);
                if (c == '[') return List(depth);
                if (c == '"' || c == '\'')
                {
                    if (c == '"' && string.CompareOrdinal(s, at, "\"\\/Date(", 0, 8) == 0)
                    {
                        var m = date.Match(s, at);
                        if (m.Success && long.TryParse(m.Groups["ticks"].Value, NumberStyles.Integer, Inv, out long ms)) { at += m.Length; return new DateTime(ms * 10000 + Epoch, DateTimeKind.Utc); }
                    }
                    return Text();
                }
                return Bare(Token());
            }

            Dictionary<string, object> Map(int depth)
            {
                var d = new Dictionary<string, object>();
                at++;
                char c;
                while ((c = Next()) != '\0' || at < s.Length)
                {
                    if (c == ':') throw Bad("Invalid object passed in, member name expected.");
                    string name = null;
                    if (c != '}')
                    {
                        name = c == '"' || c == '\'' ? Text() : Token();
                        if (Next() != ':') throw Bad("Invalid object passed in, ':' or '}' expected.");
                        at++;
                    }
                    else { if (d.Count == 0) { at++; return d; } throw Bad("Invalid object passed in, member name expected."); }
                    d[name] = Value(depth);
                    c = Next();
                    if (c == '}') { at++; return d; }
                    if (c != ',') throw Bad("Invalid object passed in, ':' or '}' expected.");
                    at++;
                }
                throw Bad("Invalid object passed in, ':' or '}' expected.");
            }

            ArrayList List(int depth)
            {
                var list = new ArrayList();
                at++;
                if (Next() == ']') { at++; return list; }
                while (true)
                {
                    if (Next() == '\0' && at >= s.Length) throw Bad("Invalid array passed in, ']' expected.");
                    if (s[at] == ']') throw Bad("Invalid array passed in, extra trailing ','.");
                    list.Add(Value(depth));
                    char c = Next();
                    if (c == ']') { at++; return list; }
                    if (c != ',') throw Bad("Invalid array passed in, ',' expected.");
                    at++;
                }
            }

            string Token()
            {
                int from = at;
                while (at < s.Length && (char.IsLetterOrDigit(s[at]) || s[at] == '.' || s[at] == '-' || s[at] == '_' || s[at] == '+')) at++;
                return s.Substring(from, at - from);
            }

            object Bare(string t)
            {
                if (t == "null") return null;
                if (t == "true") return true;
                if (t == "false") return false;
                if (t.IndexOf("e", StringComparison.OrdinalIgnoreCase) < 0)
                {
                    if (t.IndexOf('.') < 0)
                    {
                        if (int.TryParse(t, NumberStyles.Integer, Inv, out int n)) return n;
                        if (long.TryParse(t, NumberStyles.Integer, Inv, out long l)) return l;
                    }
                    if (decimal.TryParse(t, NumberStyles.Number, Inv, out decimal m)) return m;
                }
                if (double.TryParse(t, NumberStyles.Float, Inv, out double d)) return d;
                throw Bad("Invalid JSON primitive: " + t + ".");
            }

            string Text()
            {
                char end = s[at++];
                int plain = at;
                while (plain < s.Length && s[plain] != end && s[plain] != '\\') plain++;
                if (plain < s.Length && s[plain] == end) { var whole = s.Substring(at, plain - at); at = plain + 1; return whole; }
                var sb = new StringBuilder();
                while (at < s.Length)
                {
                    char c = s[at++];
                    if (c == end) return sb.ToString();
                    if (c != '\\') { sb.Append(c); continue; }
                    if (at >= s.Length) break;
                    c = s[at++];
                    switch (c)
                    {
                        case '"': case '\'': case '/': case '\\': sb.Append(c); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        case 'n': sb.Append('\n'); break;
                        case 'r': sb.Append('\r'); break;
                        case 't': sb.Append('\t'); break;
                        case 'u':
                            if (at + 4 > s.Length) throw Bad("Unrecognized escape sequence.");
                            sb.Append((char)int.Parse(s.Substring(at, 4), NumberStyles.HexNumber, Inv)); at += 4; break;
                        default: throw Bad("Unrecognized escape sequence.");
                    }
                }
                throw Bad("Unterminated string passed in.");
            }
        }

        // ---------------- into a type ----------------
        static bool CanMake(Type t) => t != null && !t.IsAbstract && !t.IsInterface && !t.IsArray && t != typeof(object) && (t.IsValueType || t.GetConstructor(BindingFlags.Public | BindingFlags.Instance, null, Type.EmptyTypes, null) != null);
        static bool AsArrayList(Type t) => t.IsArray || t == typeof(ArrayList) || t == typeof(IEnumerable) || t == typeof(IList) || t == typeof(ICollection);

        object Convert(object o, Type type)
        {
            if (o == null)
            {
                if (type == typeof(char)) return '\0';
                if (type != null && type.IsValueType && Nullable.GetUnderlyingType(type) == null) throw new InvalidOperationException("Cannot convert null to a value type.");
                return null;
            }
            var from = o.GetType();
            if (from == type) return o;
            if (o is IDictionary<string, object> map) return ToObject(map, type);
            if (o is IList list) return ToList(list, type);
            if (type == null) return o;
            if (o is int n)      // most of a save: a whole number into a wider one, without the way round through text
            {
                if (type == typeof(long)) return (long)n;
                if (type == typeof(double)) return (double)n;
                if (type == typeof(decimal)) return (decimal)n;
            }
            var to = TypeDescriptor.GetConverter(type);
            if (to.CanConvertFrom(from)) return to.ConvertFrom(null, Inv, o);
            if (to.CanConvertFrom(typeof(string)))
                return to.ConvertFromInvariantString(o is DateTime d ? d.ToUniversalTime().ToString("u", Inv) : TypeDescriptor.GetConverter(o).ConvertToInvariantString(o));
            if (type.IsAssignableFrom(from)) return o;
            throw new InvalidOperationException("Cannot convert object of type '" + from + "' to type '" + type + "'");
        }

        object ToList(IList list, Type type)
        {
            if (type == null || type == typeof(object) || AsArrayList(type))
            {
                var item = type != null && type.IsArray ? type.GetElementType() : typeof(object);
                var made = new ArrayList(list.Count);
                foreach (var x in list) made.Add(Convert(x, item == typeof(object) ? null : item));
                return type == typeof(ArrayList) || type == typeof(IEnumerable) || type == typeof(IList) || type == typeof(ICollection) ? made : (object)made.ToArray(item);
            }
            if (type.IsGenericType && type.GetGenericArguments().Length == 1)
            {
                var item = type.GetGenericArguments()[0];
                if (typeof(IEnumerable<>).MakeGenericType(item).IsAssignableFrom(type))
                {
                    var plain = typeof(List<>).MakeGenericType(item);
                    IList made;
                    if (CanMake(type) && typeof(IList).IsAssignableFrom(type)) made = (IList)Activator.CreateInstance(type);
                    else if (type.IsAssignableFrom(plain)) made = (IList)Activator.CreateInstance(plain);
                    else throw new InvalidOperationException("Type '" + type.FullName + "' is not supported for deserialization of an array.");
                    foreach (var x in list) made.Add(Convert(x, item));
                    return made;
                }
            }
            else if (CanMake(type) && typeof(IList).IsAssignableFrom(type))
            {
                var made = (IList)Activator.CreateInstance(type);
                foreach (var x in list) made.Add(Convert(x, null));
                return made;
            }
            throw new InvalidOperationException("Type '" + type.FullName + "' is not supported for deserialization of an array.");
        }

        object ToObject(IDictionary<string, object> map, Type type)
        {
            if (type != null && type.IsGenericType && (typeof(IDictionary).IsAssignableFrom(type) || type.GetGenericTypeDefinition() == typeof(IDictionary<,>)) && type.GetGenericArguments().Length == 2)
            {
                var t = type.GetGenericArguments();
                if (t[0] != typeof(string) && t[0] != typeof(object)) throw new InvalidOperationException("Type '" + type.FullName + "' is not supported for deserialization of a dictionary, keys must be strings or objects.");
                var made = (IDictionary)Activator.CreateInstance(CanMake(type) ? type : typeof(Dictionary<,>).MakeGenericType(t));
                foreach (var kv in map) made[kv.Key] = Convert(kv.Value, t[1] == typeof(object) ? null : t[1]);
                return made;
            }
            if (!CanMake(type))
            {
                if (type != null && !type.IsInstanceOfType(map)) throw new InvalidOperationException("Cannot make a '" + type.FullName + "' out of an object.");
                var made = new Dictionary<string, object>();
                foreach (var kv in map) made[kv.Key] = Convert(kv.Value, null);
                return made;
            }
            var o = Activator.CreateInstance(type);
            foreach (var kv in map)
            {
                const BindingFlags Any = BindingFlags.IgnoreCase | BindingFlags.Instance | BindingFlags.Public;
                var p = type.GetProperty(kv.Key, Any);
                if (p != null && p.GetSetMethod() != null) { p.SetValue(o, Convert(kv.Value, p.PropertyType), null); continue; }
                var f = type.GetField(kv.Key, Any);
                if (f != null) f.SetValue(o, Convert(kv.Value, f.FieldType));
            }
            return o;
        }
    }
}
