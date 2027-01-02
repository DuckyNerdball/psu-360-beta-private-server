"""Weapons Sega left unused in the beta, as real items (added 2026-12-26: 'Is there any unused weapons that never made it?', 'Yes, bring them in'). Dev tool, never shipped.
Which ones, their numbers and where they come from: sheets/unused_weapons.json. A later batch is `add` with more names.

usage: python -X utf8 tools/unused_weapons.py add <name> ... [--batch N]   rows for these weapons in the sheet, everything filled in (then change what you like by hand)
       python -X utf8 tools/unused_weapons.py make    <folder> [--batch N] <folder>/weapons.json and models/: what go writes, from the sheet and Sega's untouched files
       python -X utf8 tools/unused_weapons.py release <folder> <version>   copied once to E:/PSU backups/unusedweapons-release/<version>; the game is only ever filled from there
       python -X utf8 tools/unused_weapons.py check   <folder> [--data <DATA>] [--game <game folder>] [--all]     what is in, what go would do; changes nothing
       python -X utf8 tools/unused_weapons.py go      <folder> [--data ..] [--game ..] [--locked] [--all]         adds what is missing to the game files as they are now
       python -X utf8 tools/unused_weapons.py undo    <folder> [--data ..] [--locked] [--held-checked]            takes out only what go put in
       python -X utf8 tools/unused_weapons.py places  [--data ..]          whether the weapons already in the game stand on the model places the server's sheet names (check says it too, go refuses)
       python -X utf8 tools/unused_weapons.py sheets                       their rows in this checkout's other sheets (then tools/gen.py, build the server)

What the beta has of an unused weapon: its number, its name and explanation in three languages, its model (itemWeaponList, xf_ItemWeaponAll.afs), often a glow of its own in
that model's file, and a synthesis board with name and text. What is missing, and go adds:
 - ga_ItemParam.nbl: its row in itemWeaponParam_<type>, its stars in itemCommonInfo (823E0CC8 refuses an item past them), its board's row in itemBoardParam (rank, 5);
 - xf_BoardParam.nbl: the board's recipe, in the board's own empty row, or in another empty one (the table ends at 128, 823EB8A0 finds a row by the board's number);
 - xf_ItemShopData.afs: a price each for the weapon and the board;
 - xf_ItemWeaponAll.afs: the weapon imports of 0.6.371 put AOTI's models over 48 of Sega's (Frying Pan, Drill Knuckles, Song for Death ...): those come back from the first
   copy, byte for byte, as new entries at the end. The game loads 583; the rows weapon-models-* of sheets/game_patch.json let it load 1024 (768 until 2026-12-29);
 - xf_ItemExplaneTex and ga_Text only where Sega's text is wrong now: a board that says other stars than the finished game gave the weapon, a board under a working title.
Rows are added to the files as they are found; what other tools put in stays, before or after. Every file changed is kept as found in DATA/Unused weapons backup; undo gives
those very bytes back when nobody wrote the file since, else it takes out its own rows. The sheet's on: 0 stops the sales and drops (server/Data/UnusedWeapons.cs); the files
and the items stay, so a bag that holds one keeps it. undo takes the items out of the game: a bag that still holds one would name an item the game hasn't.
A row with `words` (batch 6, tools/aoti_unused.py, added 2026-12-29) is a weapon the beta has no name or description for: go writes both, only where the game's own line is empty; with `aoti_model` its
model comes from the AOTI 360 add-on. The sheet's off_batches stops the sales and drops of single batches.
Batches 10 to 16 (tools/aoti_missing.py): AOTI's other missing weapons; T-Mags and R-Mags among them (tools/aoti_mags.py: types 26 and 27). Batch 16 has numbers past 0D (tools/weapon_more.py: a file of
their own) and is kept out (install false) until `aoti_missing.py past on`.
Batches (added 2026-12-26, evening): a sheet row's batch (none: 1) says in which release it is. Each has its own backup folder, so any of them goes in or out by itself, in any order."""
import collections, json, os, re, shutil, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbl                      # noqa: E402
import pc_items as P            # noqa: E402
import item_explain as X        # noqa: E402
import pspi_clothes as C        # noqa: E402  (archives, cutting bytes out, writing all files at once)
import aoti_mags as G           # noqa: E402  (T-Mags and R-Mags, types 26 and 27)
import weapon_more as W         # noqa: E402  (numbers past 0D: a file of their own)

TAG, KEPT = 'tools/unused_weapons.py', 'Unused weapons backup'
AFS, LANGS = 'xf_ItemWeaponAll.afs', ('AE', 'F', 'G')
TEXTS = {l: P.TEXT if l == 'AE' else P.lang_text(l) for l in LANGS}
EXPL = {l: P.EXPLAIN.replace('_AE.', '_%s.' % l) for l in LANGS}
FILES = [P.PARAM, P.BOARD, P.SHOP, AFS] + list(TEXTS.values()) + list(EXPL.values())
RELEASES = 'E:/PSU backups/unusedweapons-release'
SHEET = os.path.join(P.SHEETS, 'unused_weapons.json')
OURS = ('UW_', 'AW_')                            # our models at the end of Sega's archive: this tool's, tools/aoti_weapons.py's
MODELS, MODEL_ROOM = 583, 0x400                  # the entries Sega's archive has; how many the game patch lets the game load
PATCH = {0x821CB6F4: 0x2F0A0000 | MODEL_ROOM, 0x821CC258: 0x2F0B0000 | MODEL_ROOM, 0x821CC4D0: 0x38C00000 | MODEL_ROOM, 0x82718620: MODEL_ROOM}      # rows weapon-models-*
TYPES = {1: 'Swords', 2: 'Knuckles', 3: 'Spears', 4: 'Double Sabers', 5: 'Axes', 6: 'Twin Sabers', 7: 'Twin Daggers', 8: 'Twin Claws', 9: 'Sabers', 10: 'Daggers', 11: 'Claws', 12: 'Whips', 13: 'Slicers',
         14: 'Rifles', 15: 'Shotguns', 16: 'Longbows', 17: 'Grenade Launchers', 18: 'Laser Cannons', 19: 'Twin Handguns', 20: 'Handguns', 21: 'Crossbows', 22: 'Cards', 23: 'Machineguns', 24: 'Rods', 25: 'Wands', 26: 'T-Mags', 27: 'R-Mags'}
MAKERS = ['GRM', 'Yohmei', 'Tenora Works', 'Kubara']
RANKS = {1: 'C', 2: 'B', 3: 'A', 4: 'S'}
ELEMENTS = {'fire': 1, 'ice': 2, 'lightning': 3, 'ground': 4, 'light': 5, 'dark': 6}
STATUS = {'burn': 1, 'poison': 2, 'infection': 3, 'shock': 4, 'silence': 5, 'freeze': 6, 'sleep': 7, 'stun': 8, 'confusion': 9}      # row +0xC (8203B280)
PROGRAM = '~/psu-work/xex/psu_demo.pe'           # its table 827175FC names each weapon's own glow

# ---- what add fills in (the sheet has the last word afterwards)
# A weapon's own sound, row +0x15: the place of the cue in Sega's ALL_WEAPONS.csb, after the plain ones: SWORD_SP_USE 1, KNUCKLE 2, SPEAR 3 ... HANDGUN 16, CROSSBOW 17, CARD 18-20,
# MACHINEGUN 21-23, then SWORD_SP2-4 24-26, KNUCKLE_SP2 27, SPEAR_SP2 28, WSAVER_SP2 29, AX_SP2 30, SAVER2_SP1-4 31-34, CLAW2_SP1-2 35-36, SAVER_SP1-4 37-40, CLAW_SP2 41, BOW_SP2 42,
# GND_SP2-3 43-44, LASER_SP2 45, TWINGUN_SP 46, HANDGUN_SP2 47, LASER_SP3 48. The beta's own rows follow it (De Ragan Slayer 1, Deva-zashi 7, Svaltus Sword 26, the paper fan 37 ...).
SOUND = {'Agito Repca': 24, 'Ice Sword Lum': 25, 'Ice Sword Pi': 25, 'Ice Sword Mil': 25, 'Gudda Igga': 2, 'Drill Knuckles': 27, 'Mugunburga': 3, 'Hand Spear': 28, 'Ank Bico': 30, 'Frying Pan Set': 32,
         'Twin Bouquets': 34, 'Twin Bearclaw': 35, 'Twin Kitty Claw': 35, 'Twin Snowy Claw': 35, 'Apocalypse': 6, 'Frying Pan': 38, 'Bouquet': 40, 'Shigga Pakuda': 12, 'Kohibumiteri': 42, 'Song for Death': 44,
         'Hand Spear S': 28, 'Twin Real H.gun G': 47, 'Real Hand Gun G': 47}      # as the beta's own Hand Spear, Twin Real Handgun and Real Hand Gun
# From the notes in the finished game's table (WeaponData.xml); Ice Sword: by its name and look
ELEMENT = {'Hand Spear S': 'light', 'Gudda Igga': 'lightning', 'Ice Sword Lum': 'ice', 'Ice Sword Pi': 'ice', 'Ice Sword Mil': 'ice'}
PERCENTS = {'Hand Spear S': 33}                  # Sega's own number, from the same notes (they also say Confusion, its level unknown: left out)
PERCENT = 29                                     # what the beta's S weapons with an element have (Crimson, Blackheart, Two-headed Ragnus)
AILMENT = {'Frying Pan': ('burn', 2), 'Hand Spear': ('silence', 1), 'Jogiri': ('poison', 2)}
STARS = {'Ice Sword Lum': 10, 'Ice Sword Pi': 10, 'Ice Sword Mil': 10}      # not in the online table: what their board says
BOARDS = {'Ice Sword Lum': '0d070100', 'Tyrant Spada': '0d01bb00', 'Ryo-Creasabra': '0d01de00', 'Twin Crea Dagger': '0d01e000', 'Creasabra': '0d01e400', 'Crea-zashi': '0d01e700', 'Twin Real H.gun G': '0d02ae00'}          # the board is named otherwise ('[B] Ice Sword', '[B] Night From Hell': twin blades, 12 stars, GRM)
# under working titles: 'Ryo-Crenata', 'TwinCrea Dagger', 'Crenata', 'Crenazashi', of the same kind, stars and maker, each between the other Crea boards
RENAME = {b: {'AE': '[B] ' + n, 'F': n + ' [B]', 'G': '[B] ' + n} for b, n in (('0d01bb00', 'Tyrant Spada'), ('0d01de00', 'Ryo-Creasabra'), ('0d01e000', 'Twin Crea Dagger'), ('0d01e400', 'Creasabra'), ('0d01e700', 'Crea-zashi'))}
# Kubara's copies ('...c'): in most types Sega's model list stands one or more places off from the names (the name Misakic has a bear's paw). A copy is its original's shape in grey, so each name takes
# the model with its original's points (E:/psu-work/aotiweapons/kubara.py: at most 0.7% of its size apart, the next one 0.9% and more); the last five by what is left, their text and the order of Sega's boards.
# The game takes a weapon's model by the number in its row's byte 2, not by the weapon's own (821DF0F8); Sega's Dagger of Serafi and Tengoh Bow use that. So a copy's row names the model's number and
# itemWeaponList stays Sega's (`places`); only where tools/pc_items.py put another model there does the copy get a free place of its own.
MODEL_OF = {'Nuckluc': '01020703', 'Neacluc': '01020603', 'Gudda Nuckluc': '01020103', 'Gudda Brebac': '01020203', 'Gudda Skelac': '01020303', 'Gudda Honc': '01020403', 'Gudda Iggac':
            '01020503', 'Spearc': '01030803', 'Spinatac': '01030703', 'Mukpearc': '01030203', 'Mugungric': '01030303', 'Mugunrukuc': '01030403', 'Muktengekic': '01030503', 'Mugunburgac':
            '01030603', 'Double Sabic': '01040103', 'Sweet Deathic': '01040203', 'Double Agitoc': '01040303', 'Ragan-Ragac': '01040403', 'Ank Deddac': '01050203', 'Ank Zagzac':
            '01050303', 'Ank Butic': '01050403', 'Twin Sabic': '01060403', 'Deathdancec': '01060503', 'Two-Headed Ragnuc': '01060603', 'Grand Crosc': '01060703', 'Tyrant Spadac':
            '01060803', 'Ryo-Sabrac': '01060903', 'Al Sevac': '01060a03', 'Twin Daggac': '01070503', 'Ryo-Dagac': '01070003', 'Shintsuki-zashic': '01070103', 'Gizaha-zashic': '01070203',
            'Togeha-zashic': '01070303', 'Tamagiri-zashic': '01070403', 'Al Dagac': '01070603', 'Sabic': '01090403', 'Jitseec': '01090503', 'Crimsic': '01090603', 'Blackheartic':
            '01090703', 'Apocalypsic': '01090803', 'Sabrac': '01090903', 'Sevarac': '01090a03', 'Daggac': '010a0503', 'Dagan-zashic': '010a0003', 'Asami-zashic': '010a0103',
            'Deva-zashic': '010a0203', 'Shiraha-zashic': '010a0303', 'Deraga-zashic': '010a0403', 'Daga Dagac': '010a0603', 'Misakic': '010b0403', 'Daiga-Misakic': '010b0503',
            'Zanshu-Misakic': '010b0603', 'Ohga-Misakic': '010b0703', 'Alteric': '01100103', 'Hanmateric': '01100203', 'Hirokteric': '01100303', 'Rikauteric': '01100403', 'Nasuyoteric':
            '01100503', 'Rodoc': '01180703', 'Granarodoc': '01180303', 'Halarodoc': '01180403', 'Kazarodoc': '01180503', 'Okarodoc': '01180603', 'Cometarac': '01190903', 'Uranusarac':
            '01190a03', 'Tesbrac': '01190b03', 'Bajurac': '01190c03', 'Aksuc': '01050103', 'Del Jagnus': '01060b03', 'Deljabaner': '01090b03', 'Halp Serafi': '010a0703', 'Wandrac':
            '01190803'}
SPELLED = {'Al Sevara': 'Al Savera', 'Derdira': 'Derdia', 'Nafli-zashi': 'Nafli-zasho', 'Double Sabic': 'Double Sabric', 'Twin Sabic': 'Twin Sabric', 'Tyrant Spadac': 'Turang Spadac', 'Daga Dagac': 'Dagac Dagac',
           'Ohga-Misakic': 'Ogha Misakic', 'Bulletmastric': 'Bulletmasteric', 'Battlestoppric': 'Battlestoperic', 'Cubo Tumac': 'Cubo Timac'}      # what the finished game's table calls them
PART = {'Pumpkinhead': '07071b00', 'Ice Sword Lum': '07071d00', 'Drill Knuckles': '07071e00', 'Frying Pan': '07072000', 'Bouquet': '07072100', 'Twin Bouquets': '07072100', 'Twin Kitty Claw': '07072300',
        'Song for Death': '07072600', 'Gaozoran Rod': '07071800', 'Hand Spear': '07070100', 'Magical Wand': '07072d00',
        'Agito Repca': '07071c00', 'Frying Pan Set': '07072000', 'Kohibumiteri': '07072700', 'Hand Spear S': '07070100', 'Real Hand Gun G': '07070100', 'Twin Real H.gun G': '07070100'}      # Kubara boards take one special part, as the beta's do
PRICES = {1: 250, 2: 2800, 3: 3600, 4: 10000, 5: 26000, 6: 36000, 7: 70000, 8: 100000, 9: 270000, 10: 520000, 11: 750000, 12: 1100000}      # what the game asks for a weapon of these stars
BOARD_PRICES = {1: 100, 2: 500, 3: 1500, 4: 4000, 5: 8000, 6: 11000, 7: 45000, 8: 45000, 9: 45000, 10: 80000, 11: 100000, 12: 120000}
KUBARA_PRICES, KUBARA_BOARDS = {3: 10000}, {3: 3000}                    # the paper fan's
SELL = 7000                                      # of 10000: item00ValueData's rate for weapons; boards have their own (P.value_get)
SMALL = {9, 10, 11, 12, 13}                      # sabers, daggers, claws, and AOTI's whips and slicers: their boards take Carlian and its like, the other blades Harnium's
FINE = {14, 18, 19}                              # rifles, lasers, twin handguns: Gamotite and its like, the other guns Meganite's
SOLD_LIKE = {(0, 1): '01010100', (0, 2): '01090500', (1, 1): '01090201', (1, 2): '01090301', (2, 1): '01090202', (2, 2): '01090402'}      # a C or B weapon stands where this one of its maker and rank does
BOARD_LIKE = {0: '0d010d00', 1: '0d011100', 2: '0d011200', 3: '0d011400'}      # and a board where Hanzo's, Shintsuki-zashi's, Mugungri's, the paper fan's do


def sheet(): return json.load(open(SHEET, encoding='utf-8'))
def load(n): return json.load(open(os.path.join(P.SHEETS, n), encoding='utf-8'))['rows']
def batch_of(row): return row.get('batch', 1)
def first_there(data):
    """Stops when an earlier batch lies in these files and the first copies it was made beside do not: the present files would pass for Sega's, and descriptions land under the wrong weapon (added 2026-12-30, a trial on
    a copy without them put Harisen Battle Fan's text where Vanda Claws' belongs)."""
    notes = sorted(d for d in os.listdir(data) if (d.startswith(KEPT) or d == 'Used items backup') and os.path.exists(os.path.join(data, d, 'made.json'))); there = os.path.join(data, P.BACKUP)
    if not notes: return
    changed = {n for d in notes for n in P.read_json(os.path.join(data, d, 'made.json'), {}).get('files', {})} & set(FILES); gone = [P.BACKUP] if not os.path.isdir(there) else sorted(n for n in changed if not os.path.exists(os.path.join(there, n)))
    if gone: raise SystemExit('THE FIRST COPIES ARE MISSING: %s lacks %s, but an earlier batch is in these files (%s). Copy the folder "%s" from the game too; nothing changed' % (there if gone != [P.BACKUP] else data, ', '.join(gone), ', '.join(notes), P.BACKUP))


def kept_of(batch): return KEPT if batch == 1 else '%s %d' % (KEPT, batch)
def kind_of(code): return int(code[2:4], 16)
def maker_of(code): return int(code[6:], 16) & 0x3F
def number_of(code): return int(code[4:6], 16)
def place_of(t): return t if t > 25 else t - 1      # a type's place in itemWeaponList: the program's own hand-held things stand between the wands and the T-Mags (tools/mag_types_patch.py)
def stem_of(t): return 'itemWeaponParam_%02d' % t
def board_table(board): return (P.KINDS + ['WpnKnock2', 'WpnShoot2', 'WpnTech2'])[int(board[2:4], 16) - 1]


# ---------------------------------------------------------------- the files

def recipe_read(boards, table, i): return P.board_recipe(boards, table, i)


def recipe_write(boards, table, i, param, out, mats):
    try: P.board_write(boards, table, i, param, out, mats)
    except ValueError as e: raise SystemExit('%s; nothing changed' % e)


class Game:
    """The files as they are now; new[...] what they will be."""
    def __init__(self, data):
        self.data, self.new = data, {}
        self.raw = {n: open(os.path.join(data, n), 'rb').read() for n in FILES}
        self.param, self.boards = (P.read_nbl(os.path.join(data, n)) for n in (P.PARAM, P.BOARD))
        self.common = P.Common(P.by_name(self.param, 'itemCommonInfo'))
        self.index = X.Index(P.by_name(self.param, 'itemExplaneIndex'), self.orig(data))
        self.at, self.values = P.value_file(self.raw[P.SHOP])
        self.texts = {l: P.read_nbl(os.path.join(data, n)) for l, n in TEXTS.items()}
        self.entries = {l: {} for l in LANGS}; self.more = W.read(self.param)

    first, writes = {}, False      # writes: go, not check
    @classmethod
    def orig(cls, data):
        if data not in cls.first:
            first_there(data)
            p = lambda n: os.path.join(data, P.BACKUP, n) if os.path.exists(os.path.join(data, P.BACKUP, n)) else os.path.join(data, n)
            cls.first[data] = (X.Index(P.by_name(P.read_nbl(p(P.PARAM)), 'itemExplaneIndex')), len(P.read_afs(open(p(P.EXPLAIN), 'rb').read())[0]))
        return cls.first[data]

    def table(self, t): return next(f for f in self.param if f.name.startswith(stem_of(t)))
    def row_at(self, code):
        f = self.table(kind_of(code)); r, m = f.root(), maker_of(code); at, k = f.u32(r + 8 + m * 4), f.d[r + 0x18 + m * 0xE + number_of(code)]
        return None if not at or k == 0xFF else at + k * 0x40

    def row(self, code):
        if W.is_more(code): return self.more[code][3] if code in self.more else None
        at = self.row_at(code); return None if at is None else bytes(self.table(kind_of(code)).d[at:at + 0x40])
    def list_at(self, code): f = P.by_name(self.param, 'itemWeaponList'); return f, f.root() + ((place_of(kind_of(code)) * 4 + maker_of(code)) * 15 + number_of(code)) * 4
    def model(self, code):
        if W.is_more(code) and (code in self.more or number_of(code) > 14): return self.more.get(code, (0xFFFF, 0xFFFF))[:2]      # the place 0E of itemWeaponList is a plain one
        f, a = self.list_at(code); return f.u16(a), f.u16(a + 2)
    def text(self, l, code): return P.text_at({f.name: P.text_groups(bytes(f.d)) for f in self.texts[l]}, P.text_place(code), l)

    def set_text(self, l, code, text):
        n, g, i = P.text_place(code); f = next(f for f in self.texts[l] if f.name == P.lang_file(n, l)); gs = P.text_groups(bytes(f.d)); gs[g][i] = text; f.d = bytearray(P.text_write(bytes(f.d), gs))

    def entry(self, code):
        if W.is_more(code): return self.more[code][2] if code in self.more else None
        n, g, i = P.text_place(code); k = P.EXPLAIN_LISTS.index(n); count = len(P.read_afs(self.raw[EXPL['AE']])[0])
        return self.index.first(k, g) + i if g < self.index.n[k] and i < self.index.size(k, g, count) else None

    def explain(self, l, code):
        e = self.entry(code)
        if e is None: return None
        o, s = P.read_afs(self.raw[EXPL[l]])[0][e]
        return X.entry_text(self.entries[l].get(e) or self.raw[EXPL[l]][o:o + s])

    def board_row(self, board):
        f = P.by_name(self.param, 'itemBoardParam'); n, at = P.groups_rows(f, int(board[2:4], 16)); i = number_of(board)
        return bytes(f.d[at + i * 2:at + i * 2 + 2]) if i < n else None

    def recipe(self, board): t = board_table(board); i = P.board_rows(self.boards, t).get(board); return None if i is None else (i, *recipe_read(self.boards, t, i))

    def finish(self):
        was = Game(self.data)
        if self.more != was.more: W.write(self.param, self.more)
        for n, now, then in [(P.PARAM, self.param, was.param), (P.BOARD, self.boards, was.boards)] + [(TEXTS[l], self.texts[l], was.texts[l]) for l in LANGS]:
            if P.pack_nbl(now) != P.pack_nbl(then): self.new[n] = P.pack_nbl(now)
        if bytes(self.values.d) != bytes(was.values.d):
            o, s = P.read_afs(self.raw[P.SHOP])[0][self.at]; fs = nbl.part(self.raw[P.SHOP][o:o + s])['files']
            if len(fs) != 1: raise SystemExit('item00ValueData.nbl holds %d files, not 1; nothing changed' % len(fs))
            self.new[P.SHOP] = P.write_afs(self.raw[P.SHOP], {self.at: P.pack_nbl([P.File(fs[0]['name'], self.values.d, self.values.ptrs)])})
        for l, new in self.entries.items():
            if new: self.new[EXPL[l]] = P.write_afs(self.raw[EXPL[l]], new)


# ---------------------------------------------------------------- the sheet's rows

def glow(files, t):
    """Row +1, the weapon's own glow: the place in the program's table (827175FC) of the ef_it_... file beside the model. From 64 on the guns' (their names from place 37). Names that
    are there twice: the first is the pair's, the second the single weapon's (the ice swords' is there three times, all the same)."""
    d = open(os.path.expanduser(PROGRAM), 'rb').read(); word = lambda a: struct.unpack('>I', d[a - 0x82000000:][:4])[0]; name = lambda a: d[a - 0x82000000:][:40].split(b'\0')[0].decode()
    names = [name(word(0x827175FC + 4 * i)) for i in range(68)]
    for f in files:
        m = re.fullmatch(r'ef_it_(rera_)?(\w+?)\.dat', f)
        if not m or m[2].endswith(('_muzzle', '_mazzle')): continue
        at = [i for i, n in enumerate(names) if n == m[2] and (i < 37) == bool(m[1]) and i]
        if at: i = at[0] if len(at) != 2 or t in (6, 7, 8, 19) else at[1]; return i if i < 37 else i + 27
    return 0


def recipe_of(name, code, stars, board, element, part):
    """The materials a board of these stars takes: one photon a star, the metal of its stars, the frame and wood of its rank, as Sega's own recipes do; where the board's text names
    its materials it names these. A Kubara board: photons, its special part, a frame, Kubara wood."""
    t, m, r = kind_of(code), maker_of(code), 1 if stars < 4 else 2 if stars < 7 else 3 if stars < 10 else 4
    photon = '07010300' if t < 14 else '07010200' if t < 24 else '07010100'
    if element: photon = '0701%02x00' % (2 + ELEMENTS[element])
    metal, frame = '0708%02x00' % (stars - 1), '07%02x%02x00' % ((2 if t in SMALL else 4) if t < 14 else (5 if t in FINE else 3) if t < 24 else 6, r - 1)
    if m == 3: rest = [[part, 1], [frame, (0, 3, 3, 5, 10)[r]], ['07100900', (0, 1, 1, 2, 3)[r]]] if part else [[metal, 3], [frame, 5], ['07100900', 1]]
    else: rest = [[metal, (0, 2, 2, 5, 3)[r]], [frame, (0, 3, 3, 5, 5)[r]], [(('07100000', '07100100', '07100200', '07100e00'), ('07100600', '07100700', '07100800', '07100c00'), ('07100300', '07100400', '07100500', '07100a00'))[m][r - 1], (0, 3, 5, 5, 3)[r]]]
    return dict(photon=photon, photons=stars, materials=rest, any_element=t < 14 and not element, rate=99 if r == 1 else 90 if t < 14 else 80)


# A weapon whose model and text stand in Sega's lists under a number that has no name, only a filler row. The number its name has belongs to a mag (01190603 is Shato in every save from before AOTI's own
# mag numbers, and again when that switch is off: server/Data/MagTypes.cs), so it takes the nameless one (added 2026-12-27).
NAMELESS = {'Wandoc': '01190d03'}


def add(names, batch=1):
    """The sheet's rows for these names."""
    import unused_numbers as N
    path = os.path.join(P.DATA, P.BACKUP); param = P.read_nbl(os.path.join(path, P.PARAM)); lst = P.by_name(param, 'itemWeaponList')
    g = Game(P.DATA); s = sheet() if os.path.exists(SHEET) else {'sheet': 'unused_weapons', 'on': 1, 'rows': []}
    texts = {f.name: P.text_groups(bytes(f.d)) for f in g.texts['AE']}
    codes, boards = {}, {}
    for t in range(1, 26):
        for m in range(4):
            for i in range(14):
                c = '01%02x%02x%02x' % (t, i, m); n = P.text_at(texts, P.text_place(c))
                if n: codes.setdefault(n.strip(), []).append(c)
    for k in (7, 1, 2, 3):
        for i in range(0xFF):
            n = P.text_at(texts, P.text_place('0d%02x%02x00' % (k, i)))
            if n and n.startswith('[B] ') and k != 7 or n and n[4:] not in boards: boards[n[4:].strip()] = '0d%02x%02x00' % (k, i)
    num = N.Numbers(P.DATA, {r['code'] for r in s['rows']}); afs = C.afs_read(open(os.path.join(path, AFS), 'rb').read())[0]
    stock = collections.defaultdict(list); [stock[r['item']].append(r['counter']) for r in load('shop_items.json') if TAG not in r.get('source', '')]
    for name in names:
        if any(r['name'] == name for r in s['rows']): print(name, 'is in the sheet already'); continue
        code = NAMELESS.get(name) or next((c for c in codes.get(name, []) if g.row(c) is None), None)
        if code is None: print('no unused weapon is called', name); continue
        t, m = kind_of(code), maker_of(code); net = num.net.get((t, N.key(SPELLED.get(name, name)))); src = MODEL_OF.get(name, code); stars = STARS.get(name) or min(net['stars'], 12) if net or name in STARS else None
        if stars is None: print(name, 'has no stars online: give it some in STARS'); continue
        r = N.rank(stars); numbers, own = num.of(t, m, stars, net); at = lst.root() + (((t - 1) * 4 + m) * 15 + number_of(src)) * 4; slot = lst.u16(at)
        files = [f['name'] for f in nbl.part(afs[slot])['files']]; board = BOARDS.get(name) or boards.get(name); el = ELEMENT.get(name); part = PART.get(name)
        row = collections.OrderedDict(code=code, name=name, type=TYPES[t], maker=MAKERS[m], rank=RANKS[r], stars=stars, install=True,
            online={'stars': net['stars'], 'pp': net['pp'], 'atp': net['atp'], 'ata': net['ata'], 'need': net['need']} if net else None, numbers=numbers, own=own, stronger=num.stronger(t, r, numbers),
            element=el or '', element_percent=PERCENTS.get(name, PERCENT) if el else 0, status=AILMENT.get(name, ('', 0))[0], status_level=AILMENT.get(name, ('', 0))[1], glow=glow(files, t), sound=SOUND.get(name, 0), price=(KUBARA_PRICES if m == 3 else {}).get(stars, PRICES[stars]),
            shops=stock[SOLD_LIKE[m, r]] if r < 3 and m < 3 else [])
        if board: row['board'] = dict(code=board, price=(KUBARA_BOARDS if m == 3 else {}).get(stars, BOARD_PRICES[stars]), shops=stock[BOARD_LIKE[m]] if r < 4 else [], **recipe_of(name, code, stars, board, el, part))
        if batch > 1: row['batch'] = batch
        if name in NAMELESS: row['nameless'] = True
        if src != code: row['model_of'] = src
        if name in SPELLED: row['online_name'] = SPELLED[name]
        s['rows'].append(row); print(code, name, RANKS[r], stars, 'stars', numbers, 'board', board)
    s['rows'].sort(key=lambda r: r['code']); write_sheet(s)


def write_sheet(s):
    """One weapon a line: easy to read, easy to change."""
    head = {k: v for k, v in s.items() if k not in ('rows', 'drops')}
    line = lambda r: '  ' + json.dumps(r, ensure_ascii=False)
    with open(SHEET, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "drops": [\n' + ',\n'.join(map(line, s.get('drops', []))) + '\n ],\n "rows": [\n' + ',\n'.join(map(line, s['rows'])) + '\n ]\n}\n')


# ---------------------------------------------------------------- made from the sheet

def weapon_row(r, like):
    """The 0x40 bytes. What the sheet doesn't name (combo, targets, grind steps) is what the beta's weapons of this type and rank have most often."""
    n, b, most = r['numbers'], bytearray(0x40), lambda f: collections.Counter(f(w['row']) for w in like).most_common(1)[0][0]
    rank = {v: k for k, v in RANKS.items()}[r['rank']]
    b[1], b[2], b[3], b[4], b[5] = r['glow'], number_of(r['code']), most(lambda x: x[3]), most(lambda x: x[4]), most(lambda x: x[5])
    struct.pack_into('>HHH', b, 6, n['atp_low'], n['atp'], n['ata'])
    b[0xC], b[0xD] = STATUS.get(r['status'], 0), r['status_level']
    struct.pack_into('>HH', b, 0xE, n['need'], int.from_bytes(most(lambda x: bytes(x[0x10:0x12])), 'big'))      # +0x10: the classes; every weapon but the mags has them all, their ranks decide
    b[0x12] = most(lambda x: x[0x12])                      # races and sexes: every weapon of the game is for all, those Sega kept for some online too
    b[0x13], b[0x14], b[0x15], b[0x16] = ELEMENTS.get(r['element'], 0), r['element_percent'], r['sound'], rank
    struct.pack_into('>HH', b, 0x18, n['pp'], n['seconds'])
    b[0x2C:0x40] = most(lambda x: bytes(x[0x2C:0x40]))
    return bytes(b)


def row_of(r, num):
    """Its row, the unnamed bytes from the weapons of its type and rank. Whips and slicers have none of ranks C and B to look at: those take the grind steps of the sabers of their rank, as the A and S ones did."""
    t, k = kind_of(r['code']), {v: k for k, v in RANKS.items()}[r['rank']]
    if G.is_mag(r['code']): return G.row_of(r, num)
    row = weapon_row(r, num.like(t, k))
    return row if t not in (12, 13) else row[:0x2C] + collections.Counter(bytes(w['row'][0x2C:0x40]) for w in num.like(9, k)).most_common(1)[0][0]


def details(f, row):
    """What the server tells the game about it, worked out from the row and its file as tools/item_details.py does."""
    d, r, le = f.d, f.root(), lambda v: struct.pack('<H', v & 0xFFFF); u = lambda a: struct.unpack_from('>H', row, a)[0]
    x51, x52, pp, grinds = d[r + 0x51], d[r + 0x52], u(0x18), 0
    while grinds < 10 and (row[0x2C + grinds] or row[0x36 + grinds]): grinds += 1
    a, t, e = bytearray(0x18), bytearray(0x14), bytearray(0x10)
    for at, v in ((4, pp), (6, u(8)), (8, u(0xA)), (0xA, u(0xE)), (0xC, u(0x10))): a[at:at + 2] = le(v)
    a[0xE], a[0xF], a[0x10], a[0x11], a[0x12], a[0x13], a[0x15], a[0x16] = row[0x12], row[0x13], row[0x14], x51, x52, row[0x16] & 0xF, grinds, row[0]
    t[0:2] = t[2:4] = le(pp); t[6], t[8], t[9] = row[0x16] & 0xF, min(row[0x13], 6), row[0x14]; t[0xA], t[0xB] = x52 if x52 < 4 else 0, x51 if x51 < 3 else 0
    e[0:4] = struct.pack('<I', row[0x15] - 1 if row[0x15] else f.u32(r + 4)); combo = f.u32(r) + row[3] * 8
    for i in range(4):
        if f.u32(r) < r and combo + i * 2 + 2 <= len(d): e[4 + i * 2:6 + i * 2] = le(f.u16(combo + i * 2))
    e[0xC], e[0xD], e[0xE], e[0xF] = row[4] | (0x80 if row[0x15] else 0), row[0], row[1], row[2]
    return {'detail': a.hex(), 'tail': t.hex(), 'equip': e.hex(), 'pp_seconds': u(0x1A), 'grind_pp': row[0x2C:0x36].hex(), 'grind_atp': row[0x36:0x40].hex()}


def board_bytes(r):
    """The board's recipe as the game keeps it: (Output 0xA4, four Material tables of 0x44). any_element: the player picks the photon, its place picks the weapon's element."""
    b, code = r['board'], bytes.fromhex(r['code']); rank = {v: k for k, v in RANKS.items()}[r['rank']]
    back = (0, 1, 5, 3, 5)[rank] if kind_of(r['code']) < 14 else (0, 1, 4, 3, 3)[rank]      # FailureTbl: what a failure gives, and the hours it takes
    out, mats = bytearray(0xA4), []
    one = lambda i, rate, el: out.__setitem__(slice(4 + i * 0x14, 0x18 + i * 0x14), code + bytes(4) + bytes([rate, 0, 0, 0]) + struct.pack('>II', el, back))
    if b['any_element']:
        for i in range(6): one(i, b['rate'], i + 1)
        one(6, b['rate'], 0); one(7, 40 if rank == 4 else 75, 0)
        n = b['photons']; mats.append(struct.pack('>I', 1) + b''.join(bytes.fromhex(p) + struct.pack('>HH', n, int(i == 7)) for i, p in enumerate(['0701%02x00' % (3 + i) for i in range(6)] + ['07010000'] * 2)))
        mats += [struct.pack('>I', 2) + (bytes.fromhex(c) + struct.pack('>HH', n, 0)) * 8 for c, n in b['materials']]
    else:
        one(0, b['rate'], ELEMENTS.get(r['element'], 0))
        mats += [struct.pack('>I', 2) + bytes.fromhex(c) + struct.pack('>HH', n, 0) + (bytes(4) + struct.pack('>HH', n, 0)) * 7 for c, n in [[b['photon'], b['photons']]] + b['materials']]
    return bytes(out), mats


def make(folder, batch=1):
    """What go writes: every weapon's bytes worked out once, so a later change of the sheet doesn't change a release."""
    import unused_numbers as N
    rows = [r for r in sheet()['rows'] if r['install'] and batch_of(r) == batch]; data = P.DATA; first = os.path.join(data, P.BACKUP); g = Game(data)
    num = N.Numbers(data, {r['code'] for r in sheet()['rows']}); rank = {v: k for k, v in RANKS.items()}; say = board_words(g) if batch > 1 else None
    lst = P.by_name(P.read_nbl(os.path.join(first, P.PARAM)), 'itemWeaponList'); datas, names = C.afs_read(open(os.path.join(first, AFS), 'rb').read()); now, _ = C.afs_read(g.raw[AFS])
    os.makedirs(os.path.join(folder, 'models'), exist_ok=True); [os.remove(os.path.join(folder, 'models', f)) for f in os.listdir(os.path.join(folder, 'models'))]
    out = []; where = places(g)
    for r in rows:
        c = r['code']; t = kind_of(c); row = row_of(r, num)
        at = lst.root() + (((t - 1 if t < 26 else 0) * 4 + maker_of(c)) * 15 + number_of(r.get('model_of', c))) * 4; slot, piece = lst.u16(at), lst.u16(at + 2); pl = where[c]; row = row[:2] + bytes([number_of(pl)]) + row[3:]
        o = {'code': c, 'name': r['name'], 'sheet': r, 'row': row.hex(), 'was': [slot, piece], 'server': details(g.table(t), row)}
        if t == G.TMAG: G.hand_in(o, True)
        if pl != c: o['place'] = pl
        if r.get('nameless'): o['over'] = {'row': g.row(c).hex(), 'stars': g.common.get(c), 'price': P.value_get(g.values, c)[0], 'names': {l: g.text(l, c) or '' for l in LANGS}}
        if 'words' in r: o['words'] = {l: [g.explain(l, c) or '', r['words'][l]] for l in LANGS}
        if 'aoti_model' in r:
            if t in (12, 13):
                import aoti_models as A
                part, (made, _) = A.PIECE[t], A.convert(r['aoti_model'])
            else:
                import aoti_missing as M
                part, to = M.like(G.LIKE.get(t, t), maker_of(c)); made = M.build(r['aoti_model'], to)      # pairs, motions, a shot's own shape
                import second_motion, weapon_effects; made = second_motion.given(c, weapon_effects.given(c, made))
            o['was'] = [0xFFFF, part]; f = 'UW_%s.nbl' % c; open(os.path.join(folder, 'models', f), 'wb').write(made)
            o['model'] = {'file': f, 'sum': C.sha(made), 'piece': part, 'sega': "AOTI's " + r['aoti_model']}
        elif g.model(pl) != (slot, piece): f, a = g.list_at(pl); o['list_was'] = bytes(f.d[a:a + 4]).hex()
        if 'aoti_model' not in r and (g.model(pl) != (slot, piece) or now[slot] != datas[slot]):
            f = 'UW_%s.nbl' % c; open(os.path.join(folder, 'models', f), 'wb').write(datas[slot]); o['model'] = {'file': f, 'sum': C.sha(datas[slot]), 'piece': piece, 'sega': C.afs_name(names[slot])}
        b = r.get('board')
        if b:
            outp, mats = board_bytes(r); o['board'] = {'code': b['code'], 'row': bytes([rank[r['rank']], 5]).hex(), 'param': b['code'] + '01', 'output': outp.hex(), 'materials': [m.hex() for m in mats]}
            texts = {}
            for l in LANGS:
                e = g.explain(l, b['code']); new = re.sub(r'(☆)(\d+)|(\d+)(☆)', lambda m: '☆%d' % r['stars'] if m[1] else '%d☆' % r['stars'], e or '', count=1)
                if say: new = say(l, r)      # what its recipe asks for, in AOTI's words, as every board since 0.6.440
                if (e or 'words' in r) and new != e: texts[l] = [e or '', new]
            if texts: o['board']['explain'] = texts
            if 'words' in r: o['board']['names'] = {l: [(g.text(l, b['code']) or ''), r['name'] + ' [B]' if l == 'F' else '[B] ' + r['name']] for l in LANGS}
            if b['code'] in RENAME: o['board']['names'] = {l: [g.text(l, b['code']), n] for l, n in RENAME[b['code']].items() if g.text(l, b['code']) != n}
        out.append(o)
    json.dump(out, open(os.path.join(folder, 'weapons.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(out), 'weapons,', sum('board' in o for o in out), 'boards,', sum('model' in o for o in out), "of Sega's models to bring back, in", folder)


def places(g):
    """{weapon: the code whose place in itemWeaponList its row names} for the whole sheet: its own; a copy's is the one that has its model, or, where that is gone, one no weapon's row names."""
    import unused_numbers as N
    first = os.path.join(P.DATA, P.BACKUP); lst = P.by_name(P.read_nbl(os.path.join(first, P.PARAM)), 'itemWeaponList'); datas, now = C.afs_read(open(os.path.join(first, AFS), 'rb').read())[0], C.afs_read(g.raw[AFS])[0]
    all_ = sheet()['rows']; own = {r['code'] for r in all_}; rows = [r for r in all_ if r['install']]      # what is kept out (batch 16) takes no place from anybody
    used = {(c[2:4], c[6:], b[2]) for c, b in N.rows(g.param).items() if c not in own} | {(r['code'][2:4], r['code'][6:], number_of(r['code'])) for r in rows if 'model_of' not in r}
    out, late = {r['code']: r['code'] for r in rows if 'model_of' not in r or W.is_more(r['code'])}, []; rows = [r for r in rows if not W.is_more(r['code'])]      # those past 0D have no place there
    for r in rows:      # AOTI's: its own place, but where one of Sega's leftover models stands there, which a copy's row may name, a free one (added 2026-12-29); a nameless filler's row may show another weapon's place (01190c03: Shato's), that one stays (2026-12-30)
        c = r['code']
        if 'aoti_model' not in r or G.is_mag(c): continue
        code = lambda k: c[:4] + '%02x' % k + c[6:]; row = g.row(c); row = None if row and r.get('nameless') and row[2] != number_of(c) and (c[2:4], c[6:], row[2]) in used else row; k = row[2] if row else number_of(c) if g.model(c) == (0xFFFF, 0xFFFF) else next((k for k in range(14, -1, -1) if g.model(code(k)) == (0xFFFF, 0xFFFF) and (c[2:4], c[6:], k) not in used), None)
        if k is None: raise SystemExit('no free place in itemWeaponList for %s' % c)
        out[c] = code(k); used.add((c[2:4], c[6:], k))
    for r in rows:
        if 'model_of' not in r: continue
        c = r['code']; at = lst.root() + (((kind_of(c) - 1) * 4 + maker_of(c)) * 15 + number_of(r['model_of'])) * 4; want = lst.u16(at), lst.u16(at + 2); code = lambda k: c[:4] + '%02x' % k + c[6:]
        k = next((k for k in range(15) if g.model(code(k)) == want), None)
        if k is None or now[want[0]] != datas[want[0]]: late.append((c, code)); continue
        out[c] = code(k); used.add((c[2:4], c[6:], k))
    for c, code in sorted(late, key=lambda x: g.row(x[0]) is None):      # the place one has in the game already stays its own while nobody else needs it (2026-12-30: a kept-out weapon had moved Ryo-Dagac)
        row = g.row(c); k = next((k for k in [*([row[2]] if row else []), number_of(c), *range(14, -1, -1)] if (c[2:4], c[6:], k) not in used), None)
        if k is None: raise SystemExit('no free place in itemWeaponList for %s' % c)
        out[c] = code(k); used.add((c[2:4], c[6:], k))
    return out


def board_words(g):
    """(language, sheet row) -> its board's text in the shape tools/used_items.py gives them all."""
    import used_items as S
    aoti = S.Aoti(); syn = [r for r in load('synthesis.json') if int(r['board'][2:4], 16) in (1, 2, 3, 4, 7, *S.NEW_KINDS)]; words = S.kinds_words(aoti, syn); own = collections.defaultdict(collections.Counter)
    for r in syn:
        m = S.HEAD['AE'].match(aoti.text('AE', r['board']).split('\n')[0])
        if m and m[1] in words and r['product'][:2] == '01': own[kind_of(r['product'])][m[1]] += 1
    def kind(l, r): t = own[kind_of(r['code'])]; return words[t.most_common(1)[0][0]][l] if t else S.HEAD[l].match(aoti.text(l, r['board']['code']).split('\n')[0])[1]
    def say(l, r): return '\n'.join([('%s %d☆' if l == 'F' else '%s ☆%d') % (kind(l, r), r['stars'])] + S.lines(g, l, recipe_row(r, '', {})))
    return say


def wanted(folder):
    w = json.load(open(os.path.join(folder, 'weapons.json'), encoding='utf-8'))
    for o in w:
        if 'model' in o:
            o['model']['bytes'] = open(os.path.join(folder, 'models', o['model']['file']), 'rb').read()
            if C.sha(o['model']['bytes']) != o['model']['sum']: raise SystemExit(o['model']['file'] + ' is not the one make wrote')
    return w


def with_later(want, g):
    """[name] of the weapons that have been given something since: AOTI's effect (tools/weapon_effects.py: a byte of the row, names and a few numbers in the pack) or the motion for the blow or shot (tools/second_motion.py:
    names in the pack). The release's own row and model then get the same, to be held against the game."""
    import second_motion as S, weapon_effects as E
    light, moves, out, datas = E.spec(), S.spec(), [], C.afs_read(g.raw[AFS])[0]
    for o in want:
        c = o['code']; r, m, row, was = light.get(c), moves.get(c), g.row(c), bytearray.fromhex(o['row'])
        if 'model' not in o or row is None: continue
        if r and row[1] == r['glow'] and was[1] == 0: was[1] = r['glow']; o['row'] = was.hex(); o['model']['bytes'] = E.made(o['model']['bytes'], r); out.append(o['name'])
        slot = g.model(o.get('place', c))[0]
        if m and slot < len(datas) and set(m['names'].values()) <= E.listed(datas[slot]) and not set(m['names'].values()) & E.listed(o['model']['bytes']): o['model']['bytes'] = S.made(o['model']['bytes'], m); out.append(o['name'])
    return sorted(set(out))


def release(folder, version):
    to = os.path.join(RELEASES, version)
    if os.path.exists(to): raise SystemExit(to + ' is there already: a release is never changed, take a new version')
    want = wanted(folder)
    if [o['sheet'] for o in want] != [r for r in sheet()['rows'] if r['install'] and batch_of(r) == batch_of(want[0]['sheet'])]: raise SystemExit('the folder is not what sheets/unused_weapons.json says now: run make again')
    shutil.copytree(folder, to)
    with open(os.path.join(to, 'release.json'), 'w') as f: json.dump({'version': version, 'server': version.split('-')[0], 'patch': {**{'%08X' % a: '%08X' % v for a, v in PATCH.items()}, **{x['address'][2:]: x['value'][2:] for x in W.rows(any(W.is_more(o['code']) for o in want)) if x['type'] == 'be32'}}, 'weapons': len(want)}, f, indent=1)
    wanted(to); print(len(want), 'weapons in', to)


def fits(have, value):
    """A patch row as a release needs it; one of the model limit may have grown since."""
    return have == value or have is not None and have >> 16 == value >> 16 and value & 0xFFFF in (0x300, 0x400) and value in {v & 0xFFFF0000 | n for v in PATCH.values() for n in (0x300, 0x400)} and have & 0xFFFF >= value & 0xFFFF


def lacks(folder, want, game):
    """What the game folder lacks for these files, in plain words."""
    out, p = [], os.path.join(folder, 'release.json')
    if not os.path.exists(p): return ['these files are not a release (%s/<version>): the game is not filled from here' % RELEASES]
    rel, patch = json.load(open(p)), os.path.join(game, 'patches', '534507E9 - PSU Private Server.patch.toml')
    t = open(patch, encoding='utf-8').read() if os.path.exists(patch) else ''
    have = {int(a, 16): int(v, 16) for a, v in re.findall(r'^\s*address = 0x([0-9A-Fa-f]+)\s*\n\s*value = 0x([0-9A-Fa-f]+)', t, re.M)}
    miss = [a for a, v in rel['patch'].items() if not fits(have.get(int(a, 16)), int(v, 16))]
    if miss: out.append('the GAME PATCH installed is not one these files fit: it must let the game load %d weapon models and, for numbers past 0D, have the rows weapon-more-* (missing at %s)' % (MODEL_ROOM, ', '.join(miss)))
    exe = os.path.join(game, 'psu-private-server', 'PSUPrivateServer.exe'); b = open(exe, 'rb').read() if os.path.exists(exe) else b''
    unknown = [o['name'] for o in want if b' ' + struct.pack('<I', int(o['code'], 16)) not in b]      # ldc.i4 <code>: its row in the server's own lists
    unknown += [o['name'] for o in want if 'over' in o and o['name'].encode('utf-16-le') not in b]      # its number was an item before, only without a name
    if unknown: out.append('the SERVER installed does not know %d of the %d weapons: %s' % (len(unknown), len(want), ', '.join(unknown[:6]) + (' ...' if len(unknown) > 6 else '')))
    return out


# ---------------------------------------------------------------- the server's sheets and the files already in the game

def places_wrong(g):
    """{weapon: words} for every weapon the game has already, of whatever batch or tool, whose model place in sheets/item_details.json is another than in the game's item files (added 2026-12-30: a new batch had moved
    Ryo-Dagac's in the sheet, batch 4 lay in the game with the old one, and the other players would have seen nothing in its holder's hand). One the game has no name for isn't in yet."""
    out = {}
    for r in load('item_details.json'):
        c = r['item']
        if c[:2] != '01' or len(r['equip']) != 32: continue
        row = g.row(c)
        if row is None or not (g.text('AE', c) or '').strip(): continue
        want = int(r['equip'][30:32], 16)
        if row[2] != want: out[c] = '%s %s: model place %02X in the server\'s sheet, %02X in the game\'s item files' % (c, g.text('AE', c), want, row[2])
    return out


# ---------------------------------------------------------------- into the game's files

def state(data, kept=KEPT): return P.read_json(os.path.join(data, kept, 'made.json'), {})


LATER = os.path.join('Used items backup', 'made.json')      # tools/used_items.py gives boards a text by their recipe; it keeps the text it found, [that, its own] (added 2026-12-26)
def later(data): return P.read_json(os.path.join(data, LATER), {}).get('own', {})


def later_was(g, l, c, text):
    """The text tools/used_items.py will put back when it goes: ours came or went under it."""
    path = os.path.join(g.data, LATER); s = P.read_json(path, {}); s['own']['text %s %s' % (l, c)][0] = text; s.get('files', {})[EXPL[l]] = {'before': '', 'after': ''}      # no longer the very bytes from before
    with open(path, 'w', encoding='utf-8') as f: json.dump(s, f, indent=1)


def put(g, want, st):
    """What is missing, into g; the report. Stops before anything is written when something else stands in the way. st: what this tool wrote, for undo."""
    rep, own = [], st.setdefault('own', {})
    sega = P.read_nbl(P.original(P.PARAM)); sb = P.by_name(sega, 'itemBoardParam'); wanted_boards = {r['board']['code'] for r in sheet_boards(want)} | {r['board']['code'] for r in sheet()['rows'] if 'board' in r}
    # models: Sega's own back at the end of the archive
    datas, names = C.afs_read(g.raw[AFS]); slots = {C.afs_name(r): i for i, r in enumerate(names)}; grown = False
    if any(G.is_mag(o['code']) for o in want): G.rooms(g, want, own, rep)
    G.longer(g, want, own, rep)
    if len(datas) < MODELS: raise SystemExit('%s has %d entries, not the %d this builds on; nothing changed' % (AFS, len(datas), MODELS))
    for o in want:
        c, m = o['code'], o.get('model'); entry = tuple(o['was']); pl = o.get('place', c)
        if m:
            if m['file'] not in slots:
                if len(datas) >= MODEL_ROOM: raise SystemExit('no room for %s: %d models are the most; nothing changed' % (o['name'], MODEL_ROOM))
                row = bytearray(names[0]); row[:32] = m['file'].encode().ljust(32, b'\0'); row[0x2C:0x30] = struct.pack('<I', len(m['bytes'])); slots[m['file']] = len(datas); datas.append(m['bytes']); names.append(bytes(row)); grown = True
                rep.append('%s %s: its own model back, entry %d' % (c, o['name'], slots[m['file']]))
            elif datas[slots[m['file']]] != m['bytes']: raise SystemExit(m['file'] + ' is in the game already and is another model; nothing changed')
            entry = (slots[m['file']], m['piece'])
        if W.is_more(c):      # number past 0D: its record, with a description's entry nobody reads
            have, new = g.more.get(c), bytes.fromhex(o['row'])
            if have and have[3] != new and own.get('a-more ' + c, [None])[0] != have[3].hex(): raise SystemExit('%s (%s) has another record already; nothing changed' % (c, o['name']))
            rec = (*entry, have[2] if have else G.free_entry(g), new)
            if have != rec: g.more[c] = rec; own['a-more ' + c] = [new.hex()]; rep.append('%s %s: record: model %d, description %d, row %s' % (c, o['name'], entry[0], rec[2], o['row']))
        elif g.model(pl) != entry:
            f, a = g.list_at(pl); old = bytes(f.d[a:a + 4]).hex()
            if old not in ('ffffffff', o.get('list_was')) and old != own.get('list ' + pl, [None, None])[1]: raise SystemExit('itemWeaponList has %s for %s (%s): another tool took the number; nothing changed' % (old, pl, o['name']))
            f.set16(a, entry[0]); f.set16(a + 2, entry[1]); own['list ' + pl] = [own.get('list ' + pl, [old])[0], bytes(f.d[a:a + 4]).hex()]
        if 'over' in o: put_over(g, o, own, rep)
        # its row
        have, new = g.row(c), bytes.fromhex(o['row'])
        if W.is_more(c): pass
        elif have is None: P.weapon_add(g.table(kind_of(c)), maker_of(c), number_of(c), new); rep.append('%s %s: row %s' % (c, o['name'], o['row']))
        elif have != new:
            if own.get('row ' + c) != have.hex(): raise SystemExit('%s (%s) has another row already: %s; nothing changed' % (c, o['name'], have.hex()))
            a = g.row_at(c); g.table(kind_of(c)).d[a:a + 0x40] = new; rep.append('%s %s: row renewed' % (c, o['name']))
        if not W.is_more(c): own['row ' + c] = o['row']
        rarity(g, c, o['sheet']['stars'] - 1, own, rep); price(g, c, o['sheet']['price'], own, rep)
        if 'words' in o: put_words(g, o, own, rep)
        if 'board' in o: put_board(g, o, own, rep, sb, wanted_boards)
    if grown: g.new[AFS] = C.afs_write(g.raw[AFS], datas, names)
    g.finish()
    return rep


def put_words(g, o, own, rep):
    """The name and description of a weapon the beta has no words for: only over an empty line, or ours (added 2026-12-29)."""
    c = o['code']
    for l in LANGS:
        have, k = g.text(l, c), 'name %s %s' % (l, c)
        if have is None: raise SystemExit('%s has no line for %s; nothing changed' % (TEXTS[l], c))
        if have != o['name']:
            if have.strip() and have != own.get(k, ['', ''])[1]: raise SystemExit('%s: %s is called %r; nothing changed' % (TEXTS[l], c, have))
            g.set_text(l, c, o['name']); own[k] = [own.get(k, [have])[0], o['name']]; rep.append('%s: %r (%s)' % (c, o['name'], l))
        old, new = o['words'][l]; have, k = g.explain(l, c), 'explain %s %s' % (l, c)
        if have is None: raise SystemExit('%s has no place for the text of %s; nothing changed' % (EXPL[l], c))
        if have != new:
            if have.strip() and have not in (old, own.get(k, ['', ''])[1]) and not (G.is_mag(c) and 'texts %d %d' % (G.lists()[maker_of(c)], kind_of(c) - 1) in own) and 'a-more ' + c not in own: raise SystemExit('%s: %s has another text; nothing changed' % (EXPL[l], c))
            g.entries[l][g.entry(c)] = X.entry_bytes(new); own[k] = [own.get(k, [have])[0], new]; rep.append('%s: its text (%s)' % (c, l))


def put_over(g, o, own, rep):
    """Sega's filler under a nameless number becomes the weapon: row, stars, price and the name its text lacks. The rest of put finds them right."""
    c, w = o['code'], o['over']; k = 'over ' + c; row = g.row(c).hex()
    if k not in own:
        if row != w['row'] or any((g.text(l, c) or '').strip() for l in LANGS): raise SystemExit('%s is no longer the nameless item it was; nothing changed' % c)
        own[k] = w
    if row in (w['row'], own.get('row ' + c)) and row != o['row']: a = g.row_at(c); g.table(kind_of(c)).d[a:a + 0x40] = bytes.fromhex(o['row']); rep.append('%s %s: row, over the nameless one' % (c, o['name']))
    if g.common.get(c) == w['stars'] != o['sheet']['stars'] - 1: g.common.set(c, o['sheet']['stars'] - 1)
    if P.value_get(g.values, c)[0] == w['price'] != o['sheet']['price']: value_set(g, c, o['sheet']['price'])
    for l in LANGS:
        if (g.text(l, c) or '') != o['name']: g.set_text(l, c, o['name']); rep.append('%s: %r (%s)' % (c, o['name'], l))


def value_set(g, c, value): slot, key = P.value_slot(g.values, c); at = g.values.u32(slot + 4); i = next(i for i in range(g.values.u16(slot)) if g.values.u32(at + i * 8) == key); g.values.set32(at + i * 8 + 4, value)


def sheet_boards(want): return [{'board': o['board']} for o in want if 'board' in o]


def rarity(g, c, stars, own, rep):
    if G.is_mag(c): G.groups(g, c)
    have = g.common.get(c)
    if have is None: g.common.extend(c, {number_of(c): stars}); rep.append('%s: %d stars' % (c, stars + 1))
    elif have != stars:
        if have != 0xC0 and own.get('stars ' + c) != have: raise SystemExit('itemCommonInfo has %d for %s, not %d; nothing changed' % (have, c, stars))
        g.common.set(c, stars); rep.append('%s: %d stars' % (c, stars + 1))
    own['stars ' + c] = stars


def price(g, c, value, own, rep):
    have = P.value_get(g.values, c)[0]
    if have != value:
        if have:
            if own.get('price ' + c) != have: raise SystemExit('%s costs %d already; nothing changed' % (c, have))
            slot, key = P.value_slot(g.values, c); at = g.values.u32(slot + 4); i = next(i for i in range(g.values.u16(slot)) if g.values.u32(at + i * 8) == key); g.values.set32(at + i * 8 + 4, value)
        else: P.value_put(g.values, c, value)
        rep.append('%s: %d Meseta' % (c, value))
    own['price ' + c] = value


def put_board(g, o, own, rep, sega, wanted_boards):
    b = o['board']; c, i, k = b['code'], number_of(b['code']), int(b['code'][2:4], 16); t = board_table(c)
    # its row {rank, 5}: Sega's place holder goes, rows another board uses stay; rows up to it are Sega's kind of filler
    f = P.by_name(g.param, 'itemBoardParam'); n, _ = P.groups_rows(f, k); new = bytes.fromhex(b['row'])
    if i >= n: P.groups_add(f, k, {j: new if j == i else bytes([0x14, 5]) for j in range(n, i + 1)}, 2); own.setdefault('itemBoardParam %d' % k, n); own['board row ' + c] = ['1405', b['row']]; rep.append('%s: itemBoardParam group %d to %d rows' % (c, k, i + 1))
    elif g.board_row(c) != new:
        old, (sn, sat) = g.board_row(c), P.groups_rows(sega, k) if k <= len(P.KINDS) else (0, 0)      # Sega's own file ends at kind 9
        if g.common.get(c) not in (None, 0xC0) and old.hex() not in ('1405', (bytes(sega.d[sat + i * 2:sat + i * 2 + 2]).hex() if i < sn else ''), own.get('board row ' + c, ['', ''])[1]): raise SystemExit('itemBoardParam has %s for %s; nothing changed' % (old.hex(), c))
        at = P.groups_rows(f, k)[1]; f.d[at + i * 2:at + i * 2 + 2] = new; own['board row ' + c] = [own.get('board row ' + c, [old.hex()])[0], b['row']]
    # the recipe
    rows, param, out, mats = P.board_rows(g.boards, t), bytes.fromhex(b['param']), bytes.fromhex(b['output']), [bytes.fromhex(m) for m in b['materials']]
    j = rows.get(c)
    if j is None:
        j = P.by_name(g.boards, t + 'Param').u16(0x10)
        if j >= P.board_room(g.boards, t):      # the table is full: the place of a board that never got a recipe and that no weapon of the sheet needs
            j = next((x for d, x in sorted(rows.items(), reverse=True) if P.board_empty(g.boards, t, x) and d not in wanted_boards and g.common.get(d) in (None, 0xC0)), None)
            if j is None: raise SystemExit('%s: the %s recipes are full; nothing changed' % (c, t))
    if recipe_read(g.boards, t, j) != (out, mats) or rows.get(c) is None:
        dummy = g.common.get(c) in (None, 0xC0) and t in P.KINDS and recipe_read(g.boards, t, j) == recipe_read(P.read_nbl(P.original(P.BOARD)), t, j)      # Sega's trial recipe on a board that is no item (Agito Repca's makes a Gigush of five Swords)
        if rows.get(c) is not None and not P.board_empty(g.boards, t, j) and 'recipe ' + c not in own and not dummy: raise SystemExit('%s has another recipe already; nothing changed' % c)
        if 'recipe ' + c not in own:
            f2 = P.by_name(g.boards, t + 'Param'); fresh = j >= f2.u16(0x10); o2, m2 = recipe_read(g.boards, t, j)
            own['recipe ' + c] = [t, j, None if fresh else bytes(f2.d[0x14 + j * 5:0x19 + j * 5]).hex(), o2.hex(), [m.hex() for m in m2]]
        recipe_write(g.boards, t, j, param, out, mats); rep.append('%s [B] %s: recipe, row %d of %s' % (c, o['name'], j, t))
    rarity(g, c, o['sheet']['stars'] - 1, own, rep); price(g, c, o['sheet']['board']['price'], own, rep)
    for l, (old, new) in b.get('names', {}).items():
        have = g.text(l, c)
        if have == new: continue
        if have != old: raise SystemExit('%s: the board %s is called %r; nothing changed' % (TEXTS[l], c, have))
        g.set_text(l, c, new); own['name %s %s' % (l, c)] = [old, new]; rep.append('%s: %r, was %r (%s)' % (c, new, old, l))
    for l, (old, new) in b.get('explain', {}).items():
        have = g.explain(l, c); over = later(g.data).get('text %s %s' % (l, c))
        if over and have == over[1]:
            if over[0] == old and g.writes: later_was(g, l, c, new); own['explain %s %s' % (l, c)] = [old, new]
            continue
        if have == new: continue
        if have != old: raise SystemExit("%s: the board %s has another text; nothing changed" % (EXPL[l], c))
        g.entries[l][g.entry(c)] = X.entry_bytes(new); own['explain %s %s' % (l, c)] = [old, new]; rep.append('%s: its text says %d stars now (%s)' % (c, o['sheet']['stars'], l))


def problems(g, want):
    """What of the weapons is not as it should be in the files read now."""
    bad, (datas, names) = [], C.afs_read(g.raw[AFS])
    for o in want:
        c = o['code']; slot, piece = g.model(o.get('place', c)); m = o.get('model'); row = g.row(c)
        if row is None or row.hex() != o['row']: bad.append('%s %s: no row' % (c, o['name'])); continue
        if W.is_more(c) and not any(f.name == W.FILE for f in g.param): bad.append('%s %s: no file' % (c, o['name']))
        if slot >= min(len(datas), MODEL_ROOM) or piece != o['was'][1] or m and datas[slot] != m['bytes'] or not m and slot != o['was'][0]: bad.append('%s %s: not its model (%d, %d)' % (c, o['name'], slot, piece))
        if g.common.get(c) != o['sheet']['stars'] - 1: bad.append('%s: stars' % c)
        if P.value_get(g.values, c)[0] != o['sheet']['price']: bad.append('%s: price' % c)
        if (g.text('AE', c) or '').strip() != o['name'] or not g.explain('AE', c): bad.append('%s: name or explanation' % c)
        bad += ['%s: name or text (%s)' % (c, l) for l, x in o.get('words', {}).items() if g.text(l, c) != o['name'] or g.explain(l, c) != x[1]]
        b = o.get('board')
        if not b: continue
        r = g.recipe(b['code'])
        if g.board_row(b['code']) != bytes.fromhex(b['row']) or r is None or r[1].hex() != b['output'] or [m.hex() for m in r[2]] != b['materials']: bad.append('%s: no recipe' % b['code'])
        if g.common.get(b['code']) != o['sheet']['stars'] - 1 or P.value_get(g.values, b['code'])[0] != o['sheet']['board']['price']: bad.append('%s: stars or price' % b['code'])
        for l, x in b.get('names', {}).items(): bad += [] if g.text(l, b['code']) == x[1] else ['%s: name (%s)' % (b['code'], l)]
        for l, x in b.get('explain', {}).items(): bad += [] if g.explain(l, b['code']) in (x[1], later(g.data).get('text %s %s' % (l, b['code']), ['', None])[1]) else ['%s: text (%s)' % (b['code'], l)]
    return bad


def others(g, want):
    """Everything the files say about all the rest: must be the same before and after."""
    listed = {o.get('place', o['code']) for o in want}; mine = {o['code'] for o in want} | {o['board']['code'] for o in want if 'board' in o}; keys = {int(c, 16) for c in mine}; out = {}
    datas, names = C.afs_read(g.raw[AFS]); out['models'] = {C.afs_name(r): C.sha(d) for r, d in zip(names, datas) if not C.afs_name(r).startswith(OURS)}
    f = P.by_name(g.param, 'itemWeaponList'); r = f.root(); out['list'] = [bytes(f.d[r + k * 4:r + k * 4 + 4]).hex() if '01%02x%02x%02x' % (k // 60 + (k < 25 * 60), k % 15, k // 15 % 4) not in listed else '' for k in range((len(f.d) - r) // 4)]
    for t in [*range(1, 26)] + [t for t in G.LIKE if any(f.name.startswith(stem_of(t)) for f in g.param)]:
        out['type %d' % t] = {c: b.hex() for m in range(4) for n in range(14) for c in ['01%02x%02x%02x' % (t, n, m)] if c not in mine for b in [g.row(c)] if b}
        f = g.table(t); r = f.root(); low = min([f.u32(r + 8 + m * 4) for m in range(4) if f.u32(r + 8 + m * 4)] + [r]); out['type %d combos' % t] = (bytes(f.d[0x10:low]).hex(), f.u32(r + 4), bytes(f.d[r + 0x50:]).hex())
    c = g.common; out['stars'] = {(t, v, k + 1, i): c.f.d[c.groups(e)[0] + s + i] for t, v, e in c.all_entries() for k, (s, n) in enumerate(zip(c.groups(e)[3], c.groups(e)[4])) for i in range(n) if '%02x%02x%02x%02x' % (t, k + 1, i, v) not in mine and c.groups(e)[0] + s + i < len(c.f.d) and c.f.d[c.groups(e)[0] + s + i] != 0xC0}
    v, r = g.values, g.values.root(); out['prices'] = {}
    for t in range(1, 0x10):
        for var in range(v.u32(r + (t - 1) * 8)):
            s = v.u32(r + (t - 1) * 8 + 4) + var * 8
            for i in range(v.u16(s)):
                a = v.u32(s + 4) + 8 * i
                if v.u32(a) not in keys: out['prices'][t, var, v.u32(a)] = (v.u32(a + 4), v.u16(s + 2))
    for k in P.KINDS + ['WpnKnock2', 'WpnShoot2', 'WpnTech2']:
        if P.by_name(g.boards, k + 'Param') is not None: out['boards ' + k] = {b: [x if isinstance(x, bytes) else [m.hex() for m in x] for x in recipe_read(g.boards, k, i)] for b, i in P.board_rows(g.boards, k).items() if b not in mine and not P.board_empty(g.boards, k, i)}
    f = P.by_name(g.param, 'itemBoardParam')
    for k in range(1, 13): n, at = P.groups_rows(f, k); out['board rows %d' % k] = [bytes(f.d[at + i * 2:at + i * 2 + 2]).hex() if '0d%02x%02x00' % (k, i) not in mine else '' for i in range(n)]
    out['numbers past 0D'] = {c: r for c, r in g.more.items() if c not in mine}
    out['tables'] = {f.name: C.sha(bytes(f.d)) for f in g.param if not f.name.startswith((W.FILE, 'itemWeaponParam_', 'itemCommonInfo', 'itemWeaponList', 'itemBoardParam', 'itemExplaneIndex'))}
    out['other recipes'] = {f.name: C.sha(bytes(f.d)) for f in g.boards if not re.search(r'(Param|Output|Material\d)\.', f.name)}
    where = {P.text_place(c) for c in mine}
    for l in LANGS: out['names ' + l] = {(f.name, a, i): s for f in g.texts[l] for a, ls in enumerate(P.text_groups(bytes(f.d))) for i, s in enumerate(ls) if (f.name.replace('_%s.' % l, '_AE.'), a, i) not in where}
    own = {(P.EXPLAIN_LISTS.index(w[0]), w[1], w[2]) for w in where}; at = {g.entry(c) for c in mine}; share = {(G.lists()[m], t - 1) for m in (1, 2) for t in G.LIKE}      # by list, group and line: a list may have moved; two makers' mags share GRM's texts until they have some
    for l in LANGS:
        d = g.raw[EXPL[l]]; L = P.read_afs(d)[0]; out['texts ' + l] = {(k, i, j): C.sha(d[L[e][0]:sum(L[e])]) for k in range(8) for i in range(g.index.n[k]) if (k, i) not in share for j in range(g.index.size(k, i, len(L))) if (k, i, j) not in own for e in [g.index.first(k, i) + j] if e not in at}
    return out


def same(a, b):
    """What of `others` changed: nothing may be gone or different; rows of filler may be new."""
    bad = []
    for k, v in a.items():
        w = b[k]
        if k.startswith('texts ') and isinstance(v, dict): bad += ['%s %s' % (k, i) for i in v if i in w and v[i] != w[i]][:3]
        elif isinstance(v, dict): bad += ['%s %s' % (k, x) for x in v if w.get(x) != v[x]][:3] + ['%s %s is new' % (k, x) for x in w if x not in v and w[x] != ''][:3]
        elif isinstance(v, list): bad += [] if w[:len(v)] == v else [k]
        elif v != w: bad.append(k)
    return bad


def take_out(g, st, want):
    """What put wrote, out of files others have written since. What others put in stays."""
    rep, own, names = [], st.get('own', {}), {o['code']: o['name'] for o in want}
    for k, v in sorted(own.items(), reverse=True):
        w = k.split()
        if w[0] in ('row', 'stars', 'price') and 'over ' + w[1] in own: continue      # goes with over
        if w[0] == 'over':
            c = w[1]
            if g.row(c).hex() != own.get('row ' + c): continue
            a = g.row_at(c); g.table(kind_of(c)).d[a:a + 0x40] = bytes.fromhex(v['row']); g.common.set(c, v['stars']); value_set(g, c, v['price']); [g.set_text(l, c, v['names'][l]) for l in LANGS]; rep.append('%s: nameless again' % c)
        elif w[0] == 'row' and (g.row(w[1]) or b'').hex() == v:
            c = w[1]; f = g.table(kind_of(c)); r = f.root(); m = maker_of(c); at = r + 0x18 + m * 0xE; i = f.d[at + number_of(c)]; place = f.u32(r + 8 + m * 4) + i * 0x40; alone = sum(x != 0xFF for x in f.d[at:at + 0xE]) == 1
            f.d[at + number_of(c)] = 0xFF
            for j in range(0xE):
                if f.d[at + j] != 0xFF and f.d[at + j] > i: f.d[at + j] -= 1
            C.cut(f, place, 0x40)
            if alone: r = f.root(); f.set32(r + 8 + m * 4, 0); f.ptrs.remove(r + 8 + m * 4)
            rep.append('%s %s: row out' % (c, names.get(c, '')))
        elif w[0] == 'a-more' and w[1] in g.more and g.more[w[1]][3].hex() == v[0]: del g.more[w[1]]; rep.append('%s %s: record out' % (w[1], names.get(w[1], '')))      # last, as its description hangs on it
        elif w[0] == 'list':
            f, a = g.list_at(w[1])
            if bytes(f.d[a:a + 4]).hex() == v[1]: f.d[a:a + 4] = bytes.fromhex(v[0])
        elif w[0] == 'stars' and g.common.get(w[1]) == v: g.common.set(w[1], 0xC0)
        elif w[0] == 'price':
            slot, key = P.value_slot(g.values, w[1]); n, at = g.values.u16(slot), g.values.u32(slot + 4); ks = [g.values.u32(at + i * 8) for i in range(n)]
            if key in ks: C.cut(g.values, at + ks.index(key) * 8, 8); slot, _ = P.value_slot(g.values, w[1]); g.values.set16(slot, n - 1)
        elif w[0] == 'board' and g.board_row(w[2]) == bytes.fromhex(v[1]):
            f = P.by_name(g.param, 'itemBoardParam'); at = P.groups_rows(f, int(w[2][2:4], 16))[1] + number_of(w[2]) * 2; f.d[at:at + 2] = bytes.fromhex(v[0])
        elif w[0] == 'recipe':
            t, j, param, out, mats = v; f = P.by_name(g.boards, t + 'Param')
            rows = P.board_rows(g.boards, t)
            if rows.get(w[1]) != j: continue
            if param and param[:8] != w[1] and param[:8] in rows: param, out, mats = w[1] + '63', '00' * 0xA4, ['00' * 0x44] * 4      # the board that had this row before us has another by now (a later batch's): it must not stand twice
            if param is None and j == f.u16(0x10) - 1:
                recipe_write(g.boards, t, j, bytes(5), bytes(0xA4), [bytes(0x44)] * 4); f.set16(0x10, j)
                for x in ['Output'] + ['Material%d' % k for k in range(1, 5)]:
                    x = P.by_name(g.boards, t + x)
                    if x.u32(x.root()) == j + 1: x.set32(x.root(), j)
            else: recipe_write(g.boards, t, j, bytes.fromhex(param or w[1] + '63'), bytes.fromhex(out), [bytes.fromhex(m) for m in mats])
            rep.append('%s: recipe out' % w[1])
        elif w[0] == 'name' and g.text(w[1], w[2]) == v[1]: g.set_text(w[1], w[2], v[0])
        elif w[0] == 'explain' and later(g.data).get('text %s %s' % (w[1], w[2]), [None])[0] == v[1]: later_was(g, w[1], w[2], v[0])
        elif w[0] == 'explain' and g.explain(w[1], w[2]) == v[1]: g.entries[w[1]][g.entry(w[2])] = X.entry_bytes(v[0])
    models_out(g, rep); G.rooms_out(g, {k: v for k, v in own.items() if k.startswith(('texts ', 'lines '))}, rep); g.finish()
    return rep


def models_out(g, rep):
    """Our models at the archive's end that no weapon names any more. One with another batch's behind it stays until that one goes: the game never asks for it."""
    datas, names = C.afs_read(g.raw[AFS]); n = len(datas); f = P.by_name(g.param, 'itemWeaponList'); r = f.root(); asked = {f.u16(r + k * 4) for k in range((len(f.d) - r) // 4)}
    while n > MODELS and C.afs_name(names[n - 1]).startswith(OURS) and n - 1 not in asked: n -= 1
    if n < len(datas): g.new[AFS] = C.afs_write(g.raw[AFS], datas[:n], names[:n]); rep.append('%d models out' % (len(datas) - n))


def shorter(g, n, kept):
    """The model archive without models nobody names any more is right, not the copy from before that still has them (another batch went out in between)."""
    return n == AFS and n in g.new and len(C.afs_read(g.new[n])[0]) < len(C.afs_read(kept)[0])


class Locks(C.Locks):
    def __init__(self, data, needed):
        super().__init__(data, needed)
        if self.want: self.want = [os.path.join(P.STAGE, n) for n in ('APPLY.lock', 'WEAPONALL.lock')]


def main():
    a = sys.argv[1:]; what = a[0] if a else ''; opt = lambda k, d: os.path.abspath(a[a.index(k) + 1]).replace('\\', '/') if k in a else d
    batch = int(a[a.index('--batch') + 1]) if '--batch' in a else 1
    if what == 'add' and len(a) > 1: return add([x for i, x in enumerate(a) if i and x != '--batch' and a[i - 1] != '--batch'], batch)
    if what == 'sheets': return sheets()
    if what == 'places':
        bad = places_wrong(Game(opt('--data', P.DATA))); print('\n'.join(bad.values()) or 'every weapon in the game has the model place the server\'s sheet names'); sys.exit(bool(bad))
    if what == 'release' and len(a) == 3: return release(os.path.abspath(a[1]), a[2])
    if what not in ('make', 'check', 'go', 'undo') or len(a) < 2: raise SystemExit(__doc__)
    folder, data = os.path.abspath(a[1]), opt('--data', P.DATA); P.DATA = data; first_there(data)
    if what == 'make': return make(folder, batch)
    want = wanted(folder); since = with_later(want, Game(data)); keep = kept_of(batch_of(want[0]['sheet'])); game = opt('--game', P.GAME if C.is_game(data) else ''); short = lacks(folder, want, game) if game else []; brief = lambda L: C.brief(L, '--all' in a)
    for x in short: print('NOT READY:', x)
    if what == 'check':
        apart = places_wrong(Game(data))
        for x in apart.values(): print('SERVER AND FILES APART:', x)
        if game and not short: print('ready: the patch and the server installed are ones these files fit')
        bad = problems(Game(data), want) + ['%s: the mags' % os.path.basename(p) for p, _ in G.game_files(want, game, True)]
        if not bad: print('all %d weapons are in, as they should be' % len(want)); sys.exit(bool(apart))
        print('%d thing(s) not in:' % len(bad)); print('\n'.join('  ' + b for b in brief(bad))); print('go would:'); print('\n'.join('  ' + r for r in brief(put(Game(data), want, state(data, keep))))); sys.exit(bool(apart))
    if P.game_running() and C.is_game(data): raise SystemExit('close the game first (it reads these files when it starts)')
    with Locks(data, '--locked' not in a):
        g, st, kept = Game(data), state(data, keep), os.path.join(data, keep)
        if what == 'go':
            if short: raise SystemExit('nothing changed')
            g.writes = True; more = G.game_files(want, game, True); before = others(g, want); apart = places_wrong(g); rep = put(g, want, st); still = places_wrong(g)
            if still and not set(still) < set(apart): raise SystemExit('the server\'s sheet and the item files would be apart: %s. The batch they are of has to go in again first (or the sheet is wrong); nothing changed' % '; '.join(still.values()))
            if g.new:
                os.makedirs(kept, exist_ok=True); sums = st.setdefault('files', {})
                for n in g.new:
                    P.backup(n)                                                       # the Item Manager's first copy, when there is none yet
                    if n in sums:                                                     # an update: the first copy stays the way back while the file was only ours
                        sums[n] = {'before': sums[n]['before'], 'after': C.sha(g.new[n])} if sums[n]['after'] == C.sha(g.raw[n]) else {'before': '', 'after': ''}
                        continue
                    with open(os.path.join(kept, n), 'wb') as f: f.write(g.raw[n])
                    sums[n] = {'before': C.sha(g.raw[n]), 'after': C.sha(g.new[n])}
                with open(os.path.join(kept, 'made.json'), 'w') as f: json.dump(st, f, indent=1)
                C.write(data, g.new, g.raw)
            if more: import aoti_weapons as A; A.write_game(more, kept, True); print('written:', ', '.join(os.path.basename(p) for p, _ in more))
            back = Game(data); bad = problems(back, want) + same(before, others(back, want))
            if bad: raise SystemExit('read back wrong, run undo: ' + '; '.join(bad[:20]))
            print('\n'.join(brief(rep)) or 'everything is in already'); print('written:', ', '.join(g.new) or 'nothing'); print('read back: they are in, everything else is as it was')
        else:
            if not st: print('nothing of this tool is in the game files'); return
            if since: raise SystemExit('nothing changed: %d of these weapons have got an effect or a motion since; first undo of tools/second_motion.py and tools/weapon_effects.py with their releases' % len(since))
            if C.is_game(data) and '--held-checked' not in a: raise SystemExit('a bag that holds one of these weapons would name an item the game no longer has. To take them out of shops and drops set on to 0 in sheets/unused_weapons.json '
                                                                              '(gen, server build); undo is for before anybody has one. Sure that nobody does: undo with --held-checked')
            rep = take_out(g, st, want)
            for n, s in st.get('files', {}).items():
                p = os.path.join(kept, n)
                if s['after'] and s['after'] == C.sha(g.raw[n]) and os.path.exists(p):
                    b = open(p, 'rb').read()
                    if C.sha(b) == s['before'] and not shorter(g, n, b): g.new[n] = b; rep.append(n + ': the very bytes from before')
            g.new = {n: b for n, b in g.new.items() if b != g.raw[n]}; C.write(data, g.new, g.raw)
            more = G.game_files(want, game, False)
            if more: import aoti_weapons as A; A.write_game(more, kept, False)
            shutil.rmtree(kept, ignore_errors=True)
            print('\n'.join(brief(rep))); print('written:', ', '.join(g.new) or 'nothing')


# ---------------------------------------------------------------- the server's sheets

def sheets():
    """The weapons' and boards' rows in the other sheets, made anew from sheets/unused_weapons.json and the game's own tables: what an item is (item_details, item_values, item_catalog), who sells it
    (shop_items), what a board makes (synthesis), the statuses they give (player_ailments). Nobody else's row is touched."""
    import unused_numbers as N
    s = sheet(); rows = sorted((r for r in s['rows'] if r['install']), key=batch_of); g = Game(P.DATA); num = N.Numbers(P.DATA, {r['code'] for r in s['rows']}); rank = {v: k for k, v in RANKS.items()}
    empty = {'detail': '0' * 48, 'tail': '63' + '0' * 38, 'equip': '0' * 32, 'pp_seconds': 0, 'grind_pp': '0' * 20, 'grind_atp': '0' * 20}
    det, val, cat, shop, syn, ail = [], [], [], [], [], []
    names = {r['item']: r['name'] for r in load('item_catalog.json')}; names.update({r['item'].lower(): r['name'] for r in P.read_json(os.path.join(P.DEV, 'Imported Items.json'), [])})
    where = places(g); order = collections.Counter(); [order.update({r['counter']: max(0, r['order'] + 1 - order[r['counter']])}) for r in load('shop_items.json') if TAG not in r.get('source', '') and 'tools/aoti_weapons.py' not in r.get('source', '') and r['order'] < 1000]
    rate = lambda c: P.value_get(g.values, c)[1]
    def item(c, name, folder, price, d):
        sell = P.sell_of(rate(c), price); src = 'unused_weapons.json; ' + TAG
        det.append({'id': 'item-' + c, 'item': c, **d, 'source': src}); val.append({'id': 'value-' + c, 'item': c, 'price': price, 'sell': sell, 'source': src}); cat.append({'id': 'item-' + c, 'item': c, 'name': name, 'folder': folder, 'price': price, 'sell': sell, 'source': src})
    taken = {(r['counter'], r['order']) for r in load('shop_items.json') if 'tools/aoti_weapons.py' in r.get('source', '')}      # Delpi stands between batch 1 and the later ones
    def sold(c, name, price, counters):
        for k in counters:
            while (k, order[k]) in taken: order[k] += 1
            shop.append({'id': '%s-%s' % (k, c), 'counter': k, 'order': order[k], 'item': c, 'name': name, 'price': price, 'source': 'unused_weapons.json; ' + TAG}); order[k] += 1
    for r in rows:
        c = r['code']; t = kind_of(c); row = row_of(r, num); row = row[:2] + bytes([number_of(where[c])]) + row[3:]; item(c, r['name'], 'Weapons - ' + TYPES[t], r['price'], details(g.table(t), row)); sold(c, r['name'], r['price'], r['shops'])
        if r['status']: ail.append({'kind': 'weapon', 'code': c, 'name': r['name'], 'status': r['status'], 'bit': '%X' % (1 << STATUS[r['status']] - 1), 'levels': [r['status_level']], 'beta_levels': [r['status_level']], 'always': 0})
        b = r.get('board')
        if not b: continue
        nm = '[B] ' + r['name'] if b['code'] in RENAME or b['code'] not in BOARDS.values() else g.text('AE', b['code']); item(b['code'], nm, 'Synthesis Boards - ' + ('Swords, Knives & Claws' if t < 14 else 'Guns' if t < 24 else 'Rods & Wands'), b['price'], empty); sold(b['code'], nm, b['price'], b['shops'])
        syn.append(recipe_row(r, nm, names))
    folders = {r['item'][:4]: r['folder'] for r in load('item_catalog.json') if TAG not in r.get('source', '')}
    for r in cat: r['folder'] = folders.get(r['item'][:4], r['folder'])
    for f, new, key in (('item_details.json', det, 'item'), ('item_values.json', val, 'item'), ('item_catalog.json', cat, 'item'), ('shop_items.json', shop, 'id'), ('synthesis.json', syn, 'board'), ('player_ailments.json', ail, 'code')):
        path = os.path.join(P.SHEETS, f); text = open(path, encoding='utf-8', newline='').read(); d = json.loads(text); mine = {r[key] for r in new} | {r['code'] for r in s['rows']} | {r['board']['code'] for r in s['rows'] if 'board' in r}
        keep = [r for r in d['rows'] if TAG not in r.get('source', '') and r.get('board', r.get('code', r.get('item', ''))) not in mine or (f == 'synthesis.json' and r['board'] not in mine) or (f == 'shop_items.json' and 'tools/aoti_weapons.py' in r.get('source', ''))]      # the Mags counter's rows stay that tool's (added 2026-12-29)
        gone = len(d['rows']) - len(keep); d['rows'] = keep + new; nl = '\r\n' if '\r\n' in text else '\n'
        if f == 'player_ailments.json': out = json.dumps({k: v for k, v in d.items() if k != 'rows'}, indent=1, ensure_ascii=False)[:-2] + ',\n "rows": [\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in d['rows']) + '\n ]\n}\n'
        else: out = json.dumps(d, indent=1, ensure_ascii=False) + ('\n' if text.endswith('\n') else '')
        if out.replace('\n', nl) != text:
            with open(path, 'w', encoding='utf-8', newline='') as h: h.write(out.replace('\n', nl))
        print('%s: %d row(s)%s' % (f, len(new), ', %d old ones out' % gone if gone else ''))

    path = os.path.join(P.SHEETS, 'technic_hits.json'); text = open(path, encoding='utf-8').read()      # a rod's or wand's low end (server/Data/TechnicHits.cs); without one it would always hit with its highest TP
    L, here = [], {r['code'] for r in rows}
    for l in text.split('\n'):      # out: a number past 0D that the sheet keeps out (install false)
        if l.startswith('  {"code": "01') and W.is_more(json.loads(l.strip().rstrip(','))['code']) and json.loads(l.strip().rstrip(','))['code'] not in here: L[-1] = L[-1] if l.endswith(',') else L[-1].rstrip(','); continue
        L.append(l)
    at = {json.loads(l.strip().rstrip(','))['code']: i for i, l in enumerate(L) if l.startswith('  {"code": "01')}
    for r in rows:
        if kind_of(r['code']) not in (24, 25, G.TMAG): continue
        line = '  ' + json.dumps({'code': r['code'], 'name': r['name'], 'low': r['numbers']['atp_low'], 'high': r['numbers']['atp']}, ensure_ascii=False); i = at.get(r['code'])
        if i is None:      # a new weapon's: where tools/technic_hits.py will write it, by type, maker and number (added 2026-12-29)
            key = lambda c: (kind_of(c), maker_of(c), number_of(c)); after = [k for c, k in at.items() if key(c) < key(r['code'])]; i = max(after) + 1; last = not L[i - 1].endswith(','); L[i - 1] = L[i - 1].rstrip(',') + ','; L.insert(i, line + ('' if last else ',')); at = {c: k + (k >= i) for c, k in at.items()}; at[r['code']] = i
        L[i] = line + (',' if L[i].endswith(',') else '')
    if '\n'.join(L) != text: json.loads('\n'.join(L)); print('technic_hits.json: %d line(s)' % len(set(L) ^ set(text.split('\n')))); open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(L))


def recipe_row(r, name, names):
    """A board's row for sheets/synthesis.json, in tools/synthesis.py's own shape (that tool writes the same from the game's file once the board is in)."""
    b = r['board']; out, mats = board_bytes(r); table, c = board_table(b['code']), b['code']
    def entry(i): return P.output_entries(out)[i]
    outputs = [{'product': e[0], 'name': r['name'], 'rate': e[1], 'element': e[2], 'rank': e[3], 'minutes': e[3] * 60} for e in map(entry, range(8)) if e[0] != '00000000']
    materials = []
    for m in mats:
        ch = [(m[4 + j * 8:8 + j * 8].hex(), struct.unpack_from('>H', m, 8 + j * 8)[0]) for j in range(8)]; ch = [x for x in ch if x[0] != '00000000']
        materials.append({'how': struct.unpack_from('>I', m, 0)[0], 'item': ch[0][0], 'name': names.get(ch[0][0], ''), 'count': ch[0][1], 'choices': [{'item': i, 'name': names.get(i, ''), 'count': n} for i, n in ch]})
    return {'id': 'synth-' + c, 'board': c, 'board_name': name, 'table': table, 'row': -1, 'board_byte': 1, 'product': r['code'], 'product_name': r['name'], 'rate': outputs[0]['rate'], 'rank': outputs[0]['rank'], 'minutes': outputs[0]['minutes'], 'materials': materials, 'outputs': outputs}


if __name__ == '__main__':
    main()
