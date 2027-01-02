using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace GameLauncher
{
    /// <summary>What a button is for: an ordinary one, the main one of its group (the blue of the editor's mode pill) or one that stops something.</summary>
    public enum Tone { Plain, Main, Stop }

    /// <summary>
    /// The launcher in the look of KurayamiAkari's Aero theme for the Level Editor (missionimporter/MainForm.Aero.cs; the design, the colours and the
    /// Infinity emblem are hers). Her painters live inside the editor's window, so these are the launcher's own. Only looks: nothing here does anything. Added 2026-12-31.
    /// </summary>
    public static class Aero
    {
        public static readonly Color Back = Color.FromArgb(26, 27, 33), Metal = Color.FromArgb(40, 42, 50), Input = Color.FromArgb(20, 21, 26), Text1 = Color.FromArgb(228, 229, 238),
            Text2 = Color.FromArgb(178, 182, 194), Hover = Color.FromArgb(255, 100, 53), On = Color.FromArgb(0, 193, 14), Edge = Color.FromArgb(12, 12, 16);

        static Color C(int r, int g, int b) => Color.FromArgb(r, g, b);

        public static GraphicsPath Round(RectangleF r, float rad)
        {
            var p = new GraphicsPath(); float d = rad * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90); p.AddArc(r.Right - d, r.Y, d, d, 270, 90); p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90); p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        static void Fill(Graphics g, RectangleF r, Color a, Color b)
        {
            if (r.Width <= 0 || r.Height <= 0) return;
            using (var br = new LinearGradientBrush(new RectangleF(r.X, r.Y - 0.5f, r.Width, r.Height + 1), a, b, LinearGradientMode.Vertical)) g.FillRectangle(br, r);
        }

        /// <summary>The ribbon's dark metal with its harder step in the middle.</summary>
        public static void PaintMetal(Graphics g, Rectangle r)
        {
            if (r.Width <= 0 || r.Height <= 0) return;
            using (var br = new LinearGradientBrush(r, C(56, 59, 68), C(28, 29, 35), LinearGradientMode.Vertical))
            {
                br.InterpolationColors = new ColorBlend { Positions = new[] { 0f, 0.5f, 0.52f, 1f }, Colors = new[] { C(56, 59, 68), C(42, 44, 52), C(36, 38, 45), C(28, 29, 35) } };
                g.FillRectangle(br, r);
            }
        }

        public static void PaintStrip(Graphics g, Rectangle r)
        {
            Fill(g, r, C(44, 46, 54), C(22, 23, 28));
            using (var hi = new Pen(Color.FromArgb(34, 255, 255, 255))) g.DrawLine(hi, 0, 0, r.Width, 0);
            using (var lo = new Pen(Edge)) g.DrawLine(lo, 0, r.Height - 1, r.Width, r.Height - 1);
        }

        /// <summary>A group's rounded glass card.</summary>
        public static void PaintCard(Graphics g, Size s)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var r = new RectangleF(1.5f, 1.5f, s.Width - 4f, s.Height - 4f);
            using (var p = Round(r, 3f))
            {
                using (var br = new LinearGradientBrush(r, Color.FromArgb(40, 255, 255, 255), Color.FromArgb(6, 255, 255, 255), LinearGradientMode.Vertical)) g.FillPath(br, p);
                using (var pen = new Pen(Color.FromArgb(90, 0, 0, 0))) g.DrawPath(pen, p);
            }
            using (var p = Round(new RectangleF(2.5f, 2.5f, s.Width - 6f, s.Height - 6f), 3f)) using (var pen = new Pen(Color.FromArgb(28, 255, 255, 255))) g.DrawPath(pen, p);
        }

        /// <summary>The dark glass of the header, with its slanted reflections.</summary>
        public static void PaintGlass(Graphics g, Rectangle r)
        {
            if (r.Width <= 0 || r.Height <= 0) return;
            Fill(g, r, C(52, 57, 68), C(22, 24, 30));
            g.SmoothingMode = SmoothingMode.AntiAlias;
            foreach (var (at, w, a) in new[] { (0.44f, 60f, 16), (0.52f, 22f, 12), (0.60f, 90f, 10), (0.76f, 30f, 14) })
            {
                float x = r.Width * at, lean = r.Height * 1.2f;
                using (var b = new SolidBrush(Color.FromArgb(a, 255, 255, 255))) g.FillPolygon(b, new[] { new PointF(x, 0), new PointF(x + w, 0), new PointF(x + w - lean, r.Height), new PointF(x - lean, r.Height) });
            }
            Fill(g, new RectangleF(0, 0, r.Width, r.Height / 2), Color.FromArgb(38, 255, 255, 255), Color.FromArgb(4, 255, 255, 255));
            using (var line = new Pen(Color.FromArgb(50, 255, 255, 255))) g.DrawLine(line, 0, r.Height - 1, r.Width, r.Height - 1);
        }

        /// <summary>Words on glass, with a soft dark edge.</summary>
        public static void GlowText(Graphics g, string s, Font f, PointF at, Color color)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var path = new GraphicsPath())
            {
                path.AddString(s, f.FontFamily, (int)f.Style, g.DpiY * f.SizeInPoints / 72f, at, StringFormat.GenericDefault);
                using (var wide = new Pen(Color.FromArgb(50, 0, 0, 0), 5f) { LineJoin = LineJoin.Round }) g.DrawPath(wide, path);
                using (var tight = new Pen(Color.FromArgb(90, 0, 0, 0), 2.5f) { LineJoin = LineJoin.Round }) g.DrawPath(tight, path);
                using (var b = new SolidBrush(color)) g.FillPath(b, path);
            }
        }

        /// <summary>Paints a button in the theme: glossy dark, orange under the mouse and pressed, grey while it can't be pressed. icon: play, server, join, stop or none.</summary>
        public static void Skin(Button b, Tone tone = Tone.Plain, string icon = null)
        {
            bool hot = false, down = false;
            b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.BackColor = Color.Transparent; b.ForeColor = Text1;
            b.FlatAppearance.MouseOverBackColor = b.FlatAppearance.MouseDownBackColor = Color.Transparent;
            b.MouseEnter += (o, e) => { hot = true; b.Invalidate(); };
            b.MouseLeave += (o, e) => { hot = down = false; b.Invalidate(); };
            b.MouseDown += (o, e) => { down = e.Button == MouseButtons.Left; b.Invalidate(); };
            b.MouseUp += (o, e) => { down = false; b.Invalidate(); };
            b.EnabledChanged += (o, e) => { if (!b.Enabled) hot = down = false; b.Invalidate(); };
            b.Paint += (o, e) => Draw(b, tone, icon, hot, down, e.Graphics);
        }

        static void Draw(Button b, Tone tone, string icon, bool hot, bool down, Graphics g)
        {
            var r = b.ClientRectangle;
            if (r.Width < 4 || r.Height < 4) return;
            Color t1, t2, b1, b2, border, text = Color.White;
            if (!b.Enabled) { t1 = C(52, 54, 62); t2 = C(44, 46, 53); b1 = C(38, 40, 46); b2 = C(42, 44, 50); border = C(26, 27, 32); text = C(112, 112, 124); }
            else if (down) { t1 = C(255, 134, 96); t2 = Hover; b1 = C(218, 68, 24); b2 = C(255, 108, 62); border = C(184, 56, 16); }
            else if (tone == Tone.Main) { t1 = C(98, 164, 238); t2 = C(62, 128, 208); b1 = C(34, 90, 172); b2 = C(50, 112, 196); border = hot ? Hover : C(16, 42, 84); }
            else if (tone == Tone.Stop) { t1 = C(226, 92, 88); t2 = C(196, 58, 56); b1 = C(158, 30, 30); b2 = C(184, 44, 42); border = hot ? Hover : C(78, 14, 14); }
            else if (hot) { t1 = C(126, 86, 78); t2 = C(92, 62, 56); b1 = C(72, 46, 42); b2 = C(112, 62, 48); border = Hover; }
            else { t1 = C(80, 84, 96); t2 = C(60, 63, 73); b1 = C(45, 47, 55); b2 = C(53, 56, 65); border = C(18, 19, 24); text = Text1; }
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var body = new RectangleF(0.5f, 0.5f, r.Width - 1.5f, r.Height - 1.5f);
            using (var path = Round(body, 3f))
            {
                using (var under = new SolidBrush(t2)) g.FillPath(under, path);
                var clip = g.Clip;
                g.SetClip(path, CombineMode.Intersect);
                Fill(g, new RectangleF(body.X, body.Y, body.Width, body.Height / 2f), t1, t2);
                Fill(g, new RectangleF(body.X, body.Y + body.Height / 2f, body.Width, body.Height / 2f + 0.5f), b1, b2);
                using (var gloss = new Pen(Color.FromArgb(b.Enabled ? 75 : 25, 255, 255, 255))) g.DrawLine(gloss, body.X + 2, body.Y + 1.5f, body.Right - 2, body.Y + 1.5f);
                if (hot && b.Enabled) using (var glow = new Pen(Color.FromArgb(130, Hover), 2.6f)) g.DrawPath(glow, path);
                g.Clip = clip;
                using (var pen = new Pen(border, hot && b.Enabled ? 1.5f : 1f)) g.DrawPath(pen, path);
            }
            if (b.Focused && b.Enabled && !hot) using (var p = Round(new RectangleF(2.5f, 2.5f, r.Width - 6f, r.Height - 6f), 2f)) using (var pen = new Pen(Color.FromArgb(70, 255, 255, 255))) g.DrawPath(pen, p);
            var words = TextRenderer.MeasureText(g, b.Text, b.Font, r.Size, TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding);
            const TextFormatFlags mid = TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix;
            if (icon == null) { TextRenderer.DrawText(g, b.Text, b.Font, r, text, mid | TextFormatFlags.NoPadding); return; }
            float size = Math.Min(20f, r.Height * 0.42f), x = (r.Width - size - 9 - words.Width) / 2f;
            Glyph(g, icon, new RectangleF(x, (r.Height - size) / 2f, size, size), text);
            TextRenderer.DrawText(g, b.Text, b.Font, new Rectangle((int)(x + size + 9), 0, words.Width + 2, r.Height), text, TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding);
        }

        static void Glyph(Graphics g, string icon, RectangleF r, Color c)
        {
            float k = r.Width / 100f;
            PointF P(float x, float y) => new PointF(r.X + x * k, r.Y + y * k);
            using (var b = new SolidBrush(c))
                switch (icon)
                {
                    case "play": g.FillPolygon(b, new[] { P(16, 4), P(96, 50), P(16, 96) }); break;
                    case "stop": using (var p = Round(new RectangleF(r.X + 12 * k, r.Y + 12 * k, 76 * k, 76 * k), 2f)) g.FillPath(b, p); break;
                    case "join":        // into a door
                        g.FillPolygon(b, new[] { P(0, 40), P(36, 40), P(36, 18), P(70, 50), P(36, 82), P(36, 60), P(0, 60) });
                        using (var pen = new Pen(c, 11 * k)) g.DrawLines(pen, new[] { P(48, 6), P(93, 6), P(93, 94), P(48, 94) });
                        break;
                    case "server":      // two boxes, each with its lamp
                        foreach (float y in new[] { 6f, 54f })
                            using (var p = new GraphicsPath(FillMode.Alternate))
                            {
                                using (var box = Round(new RectangleF(r.X, r.Y + y * k, 100 * k, 40 * k), 2f)) p.AddPath(box, false);
                                p.AddEllipse(r.X + 72 * k, r.Y + (y + 12) * k, 16 * k, 16 * k); p.AddRectangle(new RectangleF(r.X + 14 * k, r.Y + (y + 16) * k, 36 * k, 8 * k));
                                g.FillPath(b, p);
                            }
                        break;
                }
        }

        [DllImport("uxtheme.dll", CharSet = CharSet.Unicode)] static extern int SetWindowTheme(IntPtr hwnd, string app, string ids);

        /// <summary>Windows 10 and 11's own dark scroll bars for this control; older Windows keeps its light ones.</summary>
        public static void DarkScroll(Control c)
        {
            void Set() { try { SetWindowTheme(c.Handle, "DarkMode_Explorer", null); } catch { } }
            c.HandleCreated += (o, e) => Set();
            if (c.IsHandleCreated) Set();
        }

        [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

        /// <summary>Windows 10 and 11's dark title bar (attribute 20, 19 before 2004). Older Windows keeps its own.</summary>
        public static void DarkFrame(Form f)
        {
            f.HandleCreated += (o, e) => { try { int on = 1; if (DwmSetWindowAttribute(f.Handle, 20, ref on, 4) != 0) DwmSetWindowAttribute(f.Handle, 19, ref on, 4); } catch { } };
        }

        /// <summary>The round button of the editor's header, here only as the launcher's emblem.</summary>
        public static void DrawOrb(Graphics g, Rectangle r)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var c = new PointF(r.X + r.Width / 2f, r.Y + r.Height / 2f); float rad = r.Width / 2f;
            using (var path = new GraphicsPath())
            {
                path.AddEllipse(r);
                using (var pg = new PathGradientBrush(path) { CenterPoint = new PointF(c.X, c.Y + rad * 0.35f), CenterColor = C(68, 75, 94), SurroundColors = new[] { C(14, 15, 20) } }) g.FillPath(pg, path);
                using (var ring = new Pen(Color.FromArgb(184, 160, 172, 196), 1.5f)) g.DrawEllipse(ring, r);
                using (var inner = new Pen(Color.FromArgb(56, 255, 255, 255))) g.DrawEllipse(inner, r.X + 1.5f, r.Y + 1.5f, r.Width - 3, r.Height - 3);
            }
            void Shine(float side, float tall, int a)
            {
                var s = new RectangleF(r.X + side, r.Y + 1.5f, r.Width - side * 2, r.Height * tall);
                using (var b = new LinearGradientBrush(new RectangleF(s.X, s.Y - 0.5f, s.Width, s.Height + 1), Color.FromArgb(a, 255, 255, 255), Color.FromArgb(4, 255, 255, 255), LinearGradientMode.Vertical)) g.FillEllipse(b, s);
            }
            Shine(4f, 0.48f, 108);
            DrawInfinity(g, c, rad);
            Shine(6f, 0.34f, 48);
        }

        /// <summary>The Infinity emblem, drawn by KurayamiAkari for the Level Editor's orb (MainForm.Aero.cs DrawInfinity).</summary>
        static void DrawInfinity(Graphics g, PointF c, float rad)
        {
            float s = rad * 0.001895f;
            PointF Pt(float x, float y) => new PointF(c.X + (x - 514f) * s, c.Y + (y - 399f) * s);
            using (var p = new GraphicsPath(FillMode.Alternate))
            {
                // Outer white PSU Infinity ribbon silhouette (clockwise from top-right split razor spike)
                p.StartFigure();
                p.AddLine(Pt(742, 46), Pt(741, 74));
                p.AddLine(Pt(741, 74), Pt(755, 60));
                p.AddLine(Pt(755, 60), Pt(707, 178));
                p.AddBezier(Pt(707, 178), Pt(830, 176), Pt(924, 252), Pt(952, 372));
                p.AddLine(Pt(952, 372), Pt(910, 354));
                p.AddBezier(Pt(910, 354), Pt(884, 486), Pt(786, 644), Pt(636, 656));
                p.AddBezier(Pt(636, 656), Pt(548, 662), Pt(496, 604), Pt(475, 508));
                p.AddBezier(Pt(475, 508), Pt(418, 584), Pt(350, 668), Pt(276, 752));
                p.AddLine(Pt(276, 752), Pt(279, 724));
                p.AddLine(Pt(279, 724), Pt(264, 738));
                p.AddLine(Pt(264, 738), Pt(297, 653));
                p.AddBezier(Pt(297, 653), Pt(192, 666), Pt(96, 592), Pt(75, 476));
                p.AddLine(Pt(75, 476), Pt(100, 494));
                p.AddBezier(Pt(100, 494), Pt(146, 346), Pt(244, 198), Pt(372, 184));
                p.AddBezier(Pt(372, 184), Pt(452, 176), Pt(502, 232), Pt(525, 326));
                p.AddBezier(Pt(525, 326), Pt(588, 232), Pt(666, 138), Pt(742, 46));
                p.CloseFigure();
                // Left tilted almond counter-space hole
                p.StartFigure();
                p.AddBezier(Pt(464, 304), Pt(412, 290), Pt(340, 318), Pt(288, 390));
                p.AddBezier(Pt(288, 390), Pt(248, 446), Pt(238, 518), Pt(272, 544));
                p.AddBezier(Pt(272, 544), Pt(314, 574), Pt(400, 526), Pt(468, 414));
                p.AddBezier(Pt(468, 414), Pt(466, 374), Pt(465, 336), Pt(464, 304));
                p.CloseFigure();
                // Right tilted almond counter-space hole
                p.StartFigure();
                p.AddBezier(Pt(532, 424), Pt(534, 486), Pt(548, 544), Pt(582, 552));
                p.AddBezier(Pt(582, 552), Pt(640, 564), Pt(712, 494), Pt(732, 406));
                p.AddBezier(Pt(732, 406), Pt(744, 352), Pt(720, 302), Pt(680, 298));
                p.AddBezier(Pt(680, 298), Pt(626, 294), Pt(570, 354), Pt(532, 424));
                p.CloseFigure();
                using (var outline = new Pen(Color.FromArgb(235, 12, 10, 10), Math.Max(1.1f, 44f * s)) { LineJoin = LineJoin.Round }) g.DrawPath(outline, p); // Dark contrast edge
                using (var fill = new SolidBrush(Color.White)) g.FillPath(fill, p);                                                                           // Pure white ribbon fill
            }
            // Interior dark calligraphic ink flow strokes
            using (var ink = new Pen(Color.FromArgb(220, 16, 18, 24), Math.Max(0.55f, 16f * s)) { StartCap = LineCap.Round, EndCap = LineCap.Round, LineJoin = LineJoin.Round })
            {
                using (var d1 = new GraphicsPath())
                {
                    d1.AddBezier(Pt(358, 206), Pt(266, 254), Pt(184, 368), Pt(152, 496));
                    d1.AddLine(Pt(152, 496), Pt(130, 484));
                    d1.AddBezier(Pt(130, 484), Pt(146, 536), Pt(184, 588), Pt(240, 614));
                    d1.AddBezier(Pt(240, 614), Pt(194, 562), Pt(204, 440), Pt(288, 342));
                    d1.AddBezier(Pt(288, 342), Pt(344, 276), Pt(410, 242), Pt(476, 244));
                    g.DrawPath(ink, d1);
                }
                g.DrawBezier(ink, Pt(294, 334), Pt(338, 286), Pt(392, 252), Pt(468, 256));
                using (var d3 = new GraphicsPath())
                {
                    d3.AddBezier(Pt(684, 268), Pt(770, 226), Pt(832, 288), Pt(818, 398));
                    d3.AddBezier(Pt(818, 398), Pt(804, 504), Pt(716, 588), Pt(628, 594));
                    g.DrawPath(ink, d3);
                }
                g.DrawBezier(ink, Pt(786, 534), Pt(742, 578), Pt(684, 606), Pt(626, 576));
                g.DrawLine(ink, Pt(678, 198), Pt(616, 286));
                g.DrawLine(ink, Pt(568, 278), Pt(574, 316));
                g.DrawLine(ink, Pt(544, 316), Pt(548, 352));
                g.DrawLine(ink, Pt(486, 470), Pt(508, 446));
                g.DrawLine(ink, Pt(488, 516), Pt(512, 488));
                g.DrawLine(ink, Pt(906, 298), Pt(903, 334));
            }
        }
    }

    /// <summary>The glass header: the emblem, the game's name and what this is.</summary>
    public sealed class AeroHeader : Panel
    {
        readonly Font big = new Font("Segoe UI", 16f, FontStyle.Bold), small = new Font("Segoe UI", 9f);
        public AeroHeader() { DoubleBuffered = true; ResizeRedraw = true; BackColor = Aero.Back; }
        protected override void OnPaintBackground(PaintEventArgs e)
        {
            Aero.PaintGlass(e.Graphics, ClientRectangle);
            Aero.DrawOrb(e.Graphics, new Rectangle(12, 9, 45, 45));
            Aero.GlowText(e.Graphics, "Phantasy Star Universe", big, new PointF(66, 6), Color.White);
            Aero.GlowText(e.Graphics, "360 online beta · private server", small, new PointF(68, 37), Aero.Text2);
        }
        protected override void Dispose(bool all) { if (all) { big.Dispose(); small.Dispose(); } base.Dispose(all); }
    }

    /// <summary>A ribbon group: a rounded card with its name along the bottom.</summary>
    public sealed class AeroGroup : Panel
    {
        readonly string caption;
        readonly Font small = new Font("Segoe UI", 8.5f);
        public AeroGroup(string caption, Rectangle r) { this.caption = caption; Bounds = r; BackColor = Color.Transparent; DoubleBuffered = true; }
        protected override void OnPaint(PaintEventArgs e)
        {
            Aero.PaintCard(e.Graphics, Size);
            var cap = new Rectangle(3, Height - 19, Width - 7, 15);
            using (var b = new SolidBrush(Color.FromArgb(20, 0, 0, 0))) e.Graphics.FillRectangle(b, cap);
            TextRenderer.DrawText(e.Graphics, caption, small, cap, Aero.Text2, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix);
        }
        protected override void Dispose(bool all) { if (all) small.Dispose(); base.Dispose(all); }
    }

    /// <summary>A tick box: green with a white tick when it is on.</summary>
    public sealed class AeroCheck : CheckBox
    {
        bool hot;
        public AeroCheck() { SetStyle(ControlStyles.SupportsTransparentBackColor | ControlStyles.OptimizedDoubleBuffer, true); BackColor = Color.Transparent; }
        protected override void OnMouseEnter(EventArgs e) { hot = true; base.OnMouseEnter(e); Invalidate(); }
        protected override void OnMouseLeave(EventArgs e) { hot = false; base.OnMouseLeave(e); Invalidate(); }
        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaintBackground(e);
            var g = e.Graphics; g.SmoothingMode = SmoothingMode.AntiAlias;
            var r = new RectangleF(0.5f, (Height - 16) / 2f, 15, 15);
            Color up = !Enabled ? Color.FromArgb(52, 54, 62) : Checked ? Color.FromArgb(62, 226, 74) : Color.FromArgb(80, 84, 96), low = !Enabled ? Color.FromArgb(42, 44, 50) : Checked ? Color.FromArgb(0, 168, 12) : Color.FromArgb(45, 47, 55);
            using (var p = Aero.Round(r, 3f))
            {
                using (var br = new LinearGradientBrush(r, up, low, LinearGradientMode.Vertical)) g.FillPath(br, p);
                using (var pen = new Pen((hot || Focused) && Enabled ? Aero.Hover : Color.FromArgb(18, 19, 24), hot ? 1.5f : 1f)) g.DrawPath(pen, p);
            }
            if (Checked) using (var pen = new Pen(Enabled ? Color.White : Color.FromArgb(150, 152, 162), 2f) { StartCap = LineCap.Round, EndCap = LineCap.Round })
                g.DrawLines(pen, new[] { new PointF(r.X + 3.5f, r.Y + 7.5f), new PointF(r.X + 6.5f, r.Y + 10.8f), new PointF(r.X + 11.8f, r.Y + 4.3f) });
            TextRenderer.DrawText(g, Text, Font, new Rectangle(20, 0, Width - 20, Height), Enabled ? ForeColor : Color.FromArgb(112, 112, 124), TextFormatFlags.Left | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix | TextFormatFlags.NoPadding);
        }
    }

    /// <summary>A choice box with a dark edge and arrow instead of Windows' white ones.</summary>
    public sealed class AeroCombo : ComboBox
    {
        public AeroCombo() { DropDownStyle = ComboBoxStyle.DropDownList; FlatStyle = FlatStyle.Flat; BackColor = Aero.Input; ForeColor = Aero.Text1; }
        protected override void WndProc(ref Message m)
        {
            base.WndProc(ref m);
            if (m.Msg != 0x0F || Width < 24) return;      // WM_PAINT: over what Windows drew
            using (var g = Graphics.FromHwnd(Handle))
            {
                var b = new Rectangle(Width - 19, 1, 18, Height - 2);
                using (var br = new LinearGradientBrush(b, Color.FromArgb(80, 84, 96), Color.FromArgb(45, 47, 55), LinearGradientMode.Vertical)) g.FillRectangle(br, b);
                using (var pen = new Pen(Focused ? Aero.Hover : Color.FromArgb(84, 88, 102))) g.DrawRectangle(pen, 0, 0, Width - 1, Height - 1);
                g.SmoothingMode = SmoothingMode.AntiAlias;
                float x = b.X + b.Width / 2f, y = Height / 2f;
                using (var w = new SolidBrush(Enabled ? Color.White : Color.Gray)) g.FillPolygon(w, new[] { new PointF(x - 4, y - 2), new PointF(x + 4, y - 2), new PointF(x, y + 3) });
            }
        }
        protected override void OnGotFocus(EventArgs e) { base.OnGotFocus(e); Invalidate(); }
        protected override void OnLostFocus(EventArgs e) { base.OnLostFocus(e); Invalidate(); }
    }

    /// <summary>The dark strip under the ribbon, here with what the launcher is doing.</summary>
    public sealed class AeroStrip : Panel
    {
        public AeroStrip() { DoubleBuffered = true; BackColor = Aero.Back; }
        protected override void OnPaintBackground(PaintEventArgs e) => Aero.PaintStrip(e.Graphics, ClientRectangle);
    }

    /// <summary>The settings' tabs as the ribbon's.</summary>
    public sealed class AeroTabs : TabControl
    {
        int hot = -1;
        public AeroTabs()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer | ControlStyles.ResizeRedraw, true);
            SizeMode = TabSizeMode.Fixed; ItemSize = new Size(104, 28);
        }
        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            int at = -1;
            for (int i = 0; i < TabCount; i++) if (GetTabRect(i).Contains(e.Location)) at = i;
            if (at != hot) { hot = at; Invalidate(); }
        }
        protected override void OnMouseLeave(EventArgs e) { base.OnMouseLeave(e); hot = -1; Invalidate(); }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            g.Clear(Aero.Back);
            g.SmoothingMode = SmoothingMode.AntiAlias;
            var page = DisplayRectangle; page.Inflate(1, 1);
            using (var pen = new Pen(Color.FromArgb(70, 74, 86))) g.DrawRectangle(pen, page.X - 1, page.Y - 1, page.Width + 1, page.Height + 1);
            for (int i = 0; i < TabCount; i++)
            {
                var r = GetTabRect(i); bool open = i == SelectedIndex;
                var t = new RectangleF(r.X + 2.5f, r.Y + 1.5f, r.Width - 5, r.Height - 1);
                if (open || i == hot)
                    using (var p = new GraphicsPath())
                    {
                        p.AddLine(t.X, t.Bottom, t.X, t.Y + 3); p.AddArc(t.X, t.Y, 6, 6, 180, 90); p.AddArc(t.Right - 6, t.Y, 6, 6, 270, 90); p.AddLine(t.Right, t.Y + 3, t.Right, t.Bottom);
                        using (var br = new LinearGradientBrush(t, open ? Color.FromArgb(82, 87, 101) : Color.FromArgb(92, Aero.Hover), open ? Aero.Metal : Color.FromArgb(24, Aero.Hover), LinearGradientMode.Vertical)) g.FillPath(br, p);
                        using (var pen = new Pen(open ? Color.FromArgb(120, 255, 255, 255) : Color.FromArgb(215, Aero.Hover))) g.DrawPath(pen, p);
                    }
                using (var f = new Font(Font, open ? FontStyle.Bold : FontStyle.Regular))
                    TextRenderer.DrawText(g, TabPages[i].Text, f, r, open || i == hot ? Color.White : Aero.Text2, TextFormatFlags.HorizontalCenter | TextFormatFlags.VerticalCenter | TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix);
            }
        }
    }
}
