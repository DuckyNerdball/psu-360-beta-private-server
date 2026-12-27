using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

namespace PsuServer.Data
{
    /// <summary>
    /// Dice several players' threads throw (added 2026-12-27). A Random that two threads use at one moment can break for good: from then on it only gives 0, and every roll of that place (drops, damage, criticals)
    /// comes out as the first one.
    /// </summary>
    public sealed class Dice : Random
    {
        readonly object one = new object();
        public override int Next() { lock (one) return base.Next(); }
        public override int Next(int below) { lock (one) return base.Next(below); }
        public override int Next(int from, int below) { lock (one) return base.Next(from, below); }
        public override double NextDouble() { lock (one) return base.NextDouble(); }
        public override void NextBytes(byte[] b) { lock (one) base.NextBytes(b); }
    }

    /// <summary>
    /// A list that other players' threads read while its owner changes it: a bag, the arts known, what a mag keeps (added 2026-12-27). Every change puts a new array in the place of the old one, so whoever walks
    /// through it walks to the end of what was there when they began. A List threw instead ("Collection was modified", "Destination array was not long enough", or an empty place in it), and the player whose
    /// packet met that was out of the server.
    /// It is no ICollection&lt;T&gt; on purpose: ToList and the like would ask such a one for its count first and copy afterwards, and that is where the bag had grown in between.
    /// Count and then [i] are still two looks: for another player's list take Now once and use that.
    /// </summary>
    public sealed class SharedList<T> : IEnumerable<T>, IList
    {
        volatile T[] items;
        readonly object change = new object();

        public SharedList() { items = new T[0]; }
        public SharedList(IEnumerable<T> from) { items = from == null ? new T[0] : from.ToArray(); }

        /// <summary>What is in it at this moment. Not to be written to.</summary>
        public T[] Now => items;
        public int Count => items.Length;
        public T this[int i]
        {
            get => items[i];
            set { lock (change) { var n = (T[])items.Clone(); n[i] = value; items = n; } }
        }

        public void Add(T x) { lock (change) Put(items.Length, x); }
        public void Insert(int at, T x) { lock (change) Put(at, x); }
        void Put(int at, T x)
        {
            var old = items;
            if (at < 0 || at > old.Length) throw new ArgumentOutOfRangeException(nameof(at));
            var n = new T[old.Length + 1];
            Array.Copy(old, 0, n, 0, at);
            n[at] = x;
            Array.Copy(old, at, n, at + 1, old.Length - at);
            items = n;
        }

        public void AddRange(IEnumerable<T> more) { var add = more.ToArray(); lock (change) items = items.Concat(add).ToArray(); }
        public bool Remove(T x) { lock (change) { int i = Array.IndexOf(items, x); if (i < 0) return false; Cut(i, 1); return true; } }
        public void RemoveAt(int i) { lock (change) Cut(i, 1); }
        public void RemoveRange(int at, int count) { lock (change) Cut(at, count); }
        void Cut(int at, int count)
        {
            var old = items;
            if (at < 0 || count < 0 || at + count > old.Length) throw new ArgumentOutOfRangeException(nameof(at));
            var n = new T[old.Length - count];
            Array.Copy(old, 0, n, 0, at);
            Array.Copy(old, at + count, n, at, old.Length - at - count);
            items = n;
        }

        public int RemoveAll(Predicate<T> which) { lock (change) { int had = items.Length; items = items.Where(x => !which(x)).ToArray(); return had - items.Length; } }
        public void Clear() { lock (change) items = new T[0]; }
        public int IndexOf(T x) => Array.IndexOf(items, x);
        public bool Contains(T x) => IndexOf(x) >= 0;
        public T Find(Predicate<T> which) => Array.Find(items, which);
        public int FindIndex(Predicate<T> which) => Array.FindIndex(items, which);

        public IEnumerator<T> GetEnumerator() => ((IEnumerable<T>)items).GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => items.GetEnumerator();

        // the plain IList: how the save files are read (JavaScriptSerializer makes the list and calls Add)
        int IList.Add(object x) { lock (change) { Put(items.Length, (T)x); return items.Length - 1; } }
        bool IList.Contains(object x) => x is T t && Contains(t);
        int IList.IndexOf(object x) => x is T t ? IndexOf(t) : -1;
        void IList.Insert(int at, object x) => Insert(at, (T)x);
        void IList.Remove(object x) { if (x is T t) Remove(t); }
        object IList.this[int i] { get => items[i]; set => this[i] = (T)value; }
        bool IList.IsReadOnly => false;
        bool IList.IsFixedSize => false;
        void ICollection.CopyTo(Array to, int at) { var now = items; Array.Copy(now, 0, to, at, now.Length); }
        object ICollection.SyncRoot => change;
        bool ICollection.IsSynchronized => false;
    }
}
