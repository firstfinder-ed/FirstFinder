"""Fenetre de reglages d'EDMC (onglets et sauvegarde)."""
from __future__ import annotations

from .i18n import _L
from tkinter import ttk
from typing import Any
import re
import tkinter as tk

from config import config
import myNotebook as nb

from .constants import (
    K_ST_OFF,
    STAR_CLASSES,
    STAR_ROWS,
    K_ROUTE_SCOOPONLY,
    ANALYSIS_SECTIONS,
    BLOCKS,
    BLOCK_LABELS,
    COLOR_KEYS,
    COLOR_LABELS,
    DEFAULT_EXTRA,
    DEFAULT_KEYS,
    DEFAULT_THEME,
    INT_NAMES,
    K_COLOR,
    K_DEADKEY,
    K_EDASTRO,
    K_EDSM,
    K_HONKKEY,
    K_KEY_ANALYSIS,
    K_KEY_EXPLORE,
    K_KEY_TARGET,
    K_KEY_HERE,
    K_KEY_DEST,
    K_KEY_OVL,
    K_KEY_SCAN,
    K_KILLKEY,
    K_MODBOXEL,
    K_MODCOPY,
    K_MODROUTE,
    K_NEXTKEY,
    K_OUT,
    K_REPEATKEY,
    K_SPANSH,
    K_HOME,
    K_FOLD_KEYS,
    FOLD_KEYS_DEFAULT,
    K_THEME,
    LAYOUT_KEYS,
    MAX_SHORTCUT,
    THEMES,
    THEME_EN,
    THEME_LOOKS,
    VERSION,
    _INT_DEFAULTS,
    _INT_SETTINGS,
)
from .core import (
    S,
    _route_on,
    _setting_int,
    _setting_str,
    logger,
)
from .keys import (
    _parse_fold_keys,
    _combo_from_event,
    _combo_text,
    _extra_text,
    _mods_text,
    _parse_combo,
    _parse_mods,
)
from .net import (
    LIMITER,
)
from .store import (
    _save_layouts,
)
from .sources import (
    _enqueue,
)
from .route import (
    _apply_route_option,
)
from .hotkeys import (
    _hotkey_status_text,
    _start_hotkeys,
)
from .overlay import (
    _preview_overlay,
)
from .display import (
    _refresh_ui,
)
from .analysis import (
    _analysis_data,
    _analysis_text,
    _dev_report,
    _help_text,
)


_vars: dict[str, tk.IntVar] = {}


def _make(kind: str, parent, **kwargs):
    """Cree un widget ; evite myNotebook pour Checkbutton/Button (option pady refusee)."""
    if kind in ("Checkbutton", "Button", "Radiobutton", "Scale"):
        factory = getattr(tk, kind, None)
        if factory is not None:
            page_bg = getattr(nb, "PAGEBG", None)
            if page_bg and kind != "Button":
                # 0.71.0 : plus de tache grise derriere les cases sur la page blanche d'EDMC
                kwargs.setdefault("background", page_bg)
                kwargs.setdefault("activebackground", page_bg)
                kwargs.setdefault("highlightbackground", page_bg)
                if kind == "Scale":
                    kwargs.setdefault("highlightthickness", 0)
            try:
                return factory(parent, **kwargs)
            except tk.TclError:
                for opt in ("background", "activebackground", "highlightbackground"):
                    kwargs.pop(opt, None)
            try:
                return factory(parent, **kwargs)
            except Exception as ex:
                logger.debug(f"Widget {kind} refuse", exc_info=ex)
        return tk.Label(parent, text=str(kwargs.get("text", "")))
    if kind == "Frame":
        # 0.72.2 : jamais nb.Frame pour un cadre interne. Sous Windows, le Frame de myNotebook
        # place deja un espaceur avec grid en lui-meme : un pack dedans plantait toute la page
        # (« cannot use geometry manager pack ... already has slaves managed by grid »).
        page_bg = getattr(nb, "PAGEBG", None)
        try:
            return tk.Frame(parent, background=page_bg, **kwargs) if page_bg else tk.Frame(parent, **kwargs)
        except tk.TclError:
            return tk.Frame(parent)
    for factory in (getattr(nb, kind, None), getattr(ttk, kind, None)):
        if factory is None:
            continue
        try:
            return factory(parent, **kwargs)
        except Exception as ex:
            logger.debug(f"Widget {kind} refuse", exc_info=ex)
    return tk.Label(parent, text=str(kwargs.get("text", "")))


_svars: dict[str, tk.StringVar] = {}


_star_vars: dict[str, tk.IntVar] = {}


def _star_filter_rows(t) -> None:
    """Filtre par type d'etoile (0.68.0) : bulle, detours, boxels (Alt+n) et saut auto.
    Une case par classe, rangees par groupe ; la case du groupe coche ou decoche le groupe."""
    t.title(_L('Accepted star types (bubble, boxels, detours, auto jump)'))
    t.stars = True
    top = _make("Frame", t.frame)
    top.grid(row=t.row, column=0, columnspan=2, sticky=tk.W)
    t.row += 1
    group_vars: list[tuple[tk.IntVar, tuple[str, ...]]] = []

    def sync_groups(*_args) -> None:
        for gvar, classes in group_vars:
            want = 1 if all(_star_vars[c].get() for c in classes) else 0
            if gvar.get() != want:
                gvar.set(want)

    def set_all(keep) -> None:
        for c in STAR_CLASSES:
            _star_vars[c].set(1 if keep(c) else 0)
        sync_groups()

    _make("Button", top, text=_L('Scoopable only'),
          command=lambda: set_all(lambda c: c in STAR_ROWS[0][1])).pack(side=tk.LEFT)
    _make("Button", top, text=_L('All'), command=lambda: set_all(lambda c: True)).pack(
        side=tk.LEFT, padx=4)
    _make("Button", top, text=_L('Clear'), command=lambda: set_all(lambda c: False)).pack(side=tk.LEFT)
    grid = _make("Frame", t.frame)
    grid.grid(row=t.row, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
    t.row += 1
    for r, (name, classes) in enumerate(STAR_ROWS):
        gvar = tk.IntVar(value=0)
        group_vars.append((gvar, classes))

        def toggle(gvar=gvar, classes=classes) -> None:
            for c in classes:
                _star_vars[c].set(gvar.get())

        _make("Checkbutton", grid, text=name, variable=gvar, command=toggle).grid(
            row=r * 2, column=0, sticky=tk.W)
        line = None
        for i, c in enumerate(classes):
            if i % 8 == 0:  # 8 classes par ligne (naines blanches sur deux lignes)
                line = _make("Frame", grid)
                line.grid(row=r * 2 + i // 8, column=1, sticky=tk.W, padx=(8, 0))
            _make("Checkbutton", line, text=c, variable=_star_vars[c],
                  command=sync_groups).pack(side=tk.LEFT)
    sync_groups()
    t.check(_L('Keep systems whose star is still unknown (guessed boxels, undiscovered)'), "scoopunk")
    t.note(
        _L('Group box (on the left): ticks or unticks the whole group. Each class can also be ticked on its own.\nGiants (M_RedGiant, K_OrangeGiant…) follow their letter. O B A F G K M = scoopable.\nThe type comes from EDSM / Spansh. A guessed boxel has no known type: auto jump checks\nthe star in the galaxy map once the system is targeted; if it is refused, it moves\nto the next boxel without closing the map.')
    )


_NAME_RANGE = {name: (lo, hi) for _key, name, lo, hi in _INT_SETTINGS}
_NAME_DEFAULT = {name: _INT_DEFAULTS.get(key, 0) for key, name, _lo, _hi in _INT_SETTINGS}
_HELP_FG = "#5c6770"   # gris des petites explications
_DIM_FG = "#a0a0a0"
EXP_WARNING = (
    _L("These options press game keys for you, without you pressing them yourself.\nFrontier's rules (licence agreement, moderation guide) forbid automation\nin principle. They are experimental and disabled by default: at your own risk.")
)
_INK = "#11171a"       # bandeau : meme graphite que le theme overlay « Graphite cyan »
_CYAN = "#3fd0e0"


def _bold_font():
    """Police par defaut en gras (titres de section)."""
    try:
        import tkinter.font as tkfont
        f = tkfont.nametofont("TkDefaultFont").copy()
        f.configure(weight="bold")
        return f
    except Exception:
        return None


def _small_font():
    """Police par defaut, un cran plus petite (explications grises)."""
    try:
        import tkinter.font as tkfont
        f = tkfont.nametofont("TkDefaultFont").copy()
        size = int(f.cget("size") or 9)
        f.configure(size=size - 1 if size > 0 else size + 1)  # negatif = pixels
        return f
    except Exception:
        return None


def _tip(widget, text: str):
    try:
        from .bulles import Bulle
        return Bulle(widget, text)
    except Exception as ex:
        logger.debug("Bulle d'aide indisponible", exc_info=ex)
        return None


def _qmark(parent, text: str):
    """Petit « ? » : l'explication s'affiche au survol."""
    q = _make("Label", parent, text="?", cursor="question_arrow")
    try:
        q.configure(foreground="#3a7f8c", font=_bold_font())
    except Exception:
        pass
    q._ff_bulle = _tip(q, text)
    return q


def _split_label(text: str) -> tuple[str, str]:
    """« Libelle long (explication) » -> (« Libelle long », « explication ») ; libelle court garde tout."""
    m = re.fullmatch(r"(.*?)\s*\(([^()]*)\)\s*", text, re.S)
    if m and len(text) > 75:
        return m.group(1), m.group(2)
    return text, ""


_UNITS = (
    (r",? en (?:al|années-lumière)$", "al"), (r",? en %$", "%"), (r",? en secondes$", "s"),
    (r",? en pixels$", "px"), (r",? en 1/10 s$", "1/10 s"), (r",? en 1/10$", "1/10"),
    (r" \(m\)$", "m"), (r",? en m$", "m"), (r", %$", "%"),
    # multilangue : memes unites dans les libelles anglais
    (r",? in (?:ly|light-years)$", "al"), (r",? in %$", "%"), (r",? in seconds$", "s"),
    (r",? in pixels$", "px"), (r",? in 1/10 s$", "1/10 s"), (r",? in 1/10$", "1/10"),
    (r",? in m$", "m"),
)


def _theme_label(key: str) -> str:
    """1.2.23 : nom du theme affiche dans la langue d'EDMC (la cle enregistree reste francaise)."""
    return _L(THEME_EN.get(key, key))


def _theme_key(label: str) -> str:
    """Nom affiche -> cle du theme (celle enregistree dans les reglages)."""
    for key in THEMES:
        if label in (key, _theme_label(key)):
            return key
    return label


class _Tab:
    """Ligne par ligne : titres, notes, cases et champs d'un onglet de reglages.
    0.71.0 : titres en gras avec filet, longues notes rangees dans un « ? » au survol,
    unite a droite des champs, options dependantes decalees et grisees, bouton Retablir."""

    def __init__(self, frame) -> None:
        self.frame = frame
        self.row = 0
        self.names: list[str] = []          # reglages entiers de l'onglet (pour Retablir)
        self.strings: dict[str, str] = {}   # champs texte de l'onglet -> valeur par defaut
        self.stars = False
        self._title_box = None
        self._title_tip: list[str] = []
        self._title_q = None
        self.last = None                    # dernier widget de saisie cree
        try:
            frame.columnconfigure(3, weight=1)
        except Exception:
            pass

    def title(self, text: str, tip: str = "") -> None:
        box = _make("Frame", self.frame)
        box.grid(row=self.row, column=0, columnspan=4, sticky=tk.EW, pady=(10, 2))
        lab = _make("Label", box, text=text)
        try:
            f = _bold_font()
            if f is not None:
                lab.configure(font=f)
        except Exception:
            pass
        lab.grid(row=0, column=0, sticky=tk.W)
        try:
            ttk.Separator(box, orient="horizontal").grid(row=0, column=2, sticky=tk.EW, padx=(8, 0))
            box.columnconfigure(2, weight=1)
        except Exception:
            pass
        self._title_box = box
        self._title_tip = []
        self._title_q = None
        self._bare = True        # rien encore sous ce titre
        self.row += 1
        if tip:
            self._add_title_tip(tip)

    def _add_title_tip(self, text: str) -> None:
        self._title_tip.append(text.strip())
        full = "\n\n".join(self._title_tip)
        if self._title_q is None:
            if self._title_box is None:
                return
            self._title_q = _qmark(self._title_box, full)
            self._title_q.grid(row=0, column=1, padx=(6, 0))
        elif getattr(self._title_q, "_ff_bulle", None) is not None:
            self._title_q._ff_bulle.text = full

    def pad(self, indent: int = 0) -> int:
        """Retrait a gauche : 12 px sous un titre, 18 px de plus par niveau de dependance."""
        return (12 if self._title_box is not None else 0) + 18 * indent

    def help(self, text: str, indent: int = 1) -> None:
        """Une ligne d'explication grise sous le reglage."""
        w = _make("Label", self.frame, text=text, justify=tk.LEFT)
        try:
            w.configure(foreground=_HELP_FG, font=_small_font())
        except Exception:
            pass
        w.grid(row=self.row, column=0, columnspan=4, sticky=tk.W, padx=(self.pad(indent), 0))
        self.row += 1

    def note(self, text: str) -> None:
        """Note courte : ligne grise. Note longue : rangee dans le « ? » du titre de la section."""
        short = "\n" not in text.strip() and len(text) <= 95
        if getattr(self, "_bare", False):
            # section faite seulement de texte (ex. Recommandations EDSM) : on la laisse lisible
            self.help(text.strip(), indent=0)
            return
        if not short and self._title_box is not None:
            self._add_title_tip(" ".join(l.strip() for l in text.strip().splitlines()))
            return
        _make("Label", self.frame, text=text, justify=tk.LEFT).grid(
            row=self.row, column=0, columnspan=4, sticky=tk.W, padx=(self.pad(), 0)
        )
        self.row += 1

    def _depend(self, widgets, parent: str | None) -> None:
        if not parent or parent not in _vars:
            return
        var = _vars[parent]

        def sync(*_args) -> None:
            try:
                on = bool(var.get())
            except (tk.TclError, ValueError):
                on = True
            for w in widgets:
                try:
                    w.configure(state=tk.NORMAL if on else tk.DISABLED)
                except Exception:
                    pass

        try:
            var.trace_add("write", sync)
        except Exception as ex:
            logger.debug("trace_add indisponible", exc_info=ex)
        sync()

    def check(self, text: str, key: str, tip: str = "", indent: int = 0,
              parent: str | None = None) -> None:
        label, extra = _split_label(text) if not tip else (text, "")
        tip = tip or extra
        holder = _make("Frame", self.frame)
        holder.grid(row=self.row, column=0, columnspan=4, sticky=tk.W, padx=(self.pad(indent), 0))
        cb = _make("Checkbutton", holder, text=label, variable=_vars[key])
        cb.pack(side=tk.LEFT)
        if tip:
            _qmark(holder, tip).pack(side=tk.LEFT, padx=(6, 0))
        self._depend([cb], parent)
        self.names.append(key)
        self._bare = False
        self.last = cb
        self.row += 1

    def field(self, label: str, key: str, unit: str = "", tip: str = "", indent: int = 0,
              parent: str | None = None) -> None:
        if not tip:
            m = re.fullmatch(r"(.*?)\s*\(([^()]*)\)\s*", label, re.S)
            if m and re.search(r"-?\d+\s*-\s*-?\d+", m.group(2)):
                # plage « (0-100) » retiree : la vraie plage va dans la bulle ; le reste devient l'aide
                label = m.group(1)
                rest = re.sub(r"-?\d+\s*-\s*-?\d+,?\s*", "", m.group(2)).strip(" ,;")
                tip = rest[:1].upper() + rest[1:] + "." if rest else ""
            elif "(" in label:
                label, tip = _split_label(label)
        if not unit:
            for pat, u in _UNITS:
                if re.search(pat, label):
                    label, unit = re.sub(pat, "", label), u
                    break
        lo_hi = _NAME_RANGE.get(key)
        rng = _L('Allowed values: {v1} to {v2}.').format(v1=lo_hi[0], v2=lo_hi[1]) if lo_hi else ""
        if tip and rng:
            tip = f"{tip}\n{rng}"
        lab = _make("Label", self.frame, text=label)
        lab.grid(row=self.row, column=0, sticky=tk.W, padx=(self.pad(indent), 12))
        ent = _make("Entry", self.frame, textvariable=_vars[key], width=8)
        ent.grid(row=self.row, column=1, sticky=tk.W, pady=1)
        tail = _make("Frame", self.frame)
        tail.grid(row=self.row, column=2, columnspan=2, sticky=tk.W)
        if unit:
            _make("Label", tail, text=_L({"al": "ly", "sauts": "jumps"}.get(unit, unit))).pack(side=tk.LEFT, padx=(4, 0))
        if tip:
            _qmark(tail, tip).pack(side=tk.LEFT, padx=(6, 0))
        elif rng:
            _tip(ent, rng)  # plage seule : au survol du champ, sans « ? » de plus
        self._depend([lab, ent], parent)
        self.names.append(key)
        self._bare = False
        self.last = ent
        self.row += 1

    def combo(
        self, label: str, key: str, parser=None, mods_only: bool = False, default: str = "",
        capture: bool = True, allow_empty: bool = False, bare: bool = False,
        tip: str = "", parent: str | None = None,
    ) -> None:
        if not tip:
            label, tip = _split_label(label) if "(" in label else (label, "")
        lab = _make("Label", self.frame, text=label)
        lab.grid(row=self.row, column=0, sticky=tk.W, padx=(self.pad(), 12))
        holder = _make("Frame", self.frame)
        holder.grid(row=self.row, column=1, columnspan=3, sticky=tk.W)
        var = _svars[key]
        self.strings[key] = default
        entry = _make("Entry", holder, textvariable=var, width=20)
        entry.grid(row=0, column=0)
        if capture:
            def on_key(event):
                if event.keysym in ("BackSpace", "Delete") and not event.state & 0x5:
                    var.set(default)
                    return "break"
                text = _combo_from_event(
                    event.state, event.keycode, event.keysym, mods_only, bare
                )
                if text:
                    var.set(text)
                return "break"

            try:
                entry.bind("<KeyPress>", on_key)
            except Exception as ex:
                logger.debug("Capture de touches indisponible", exc_info=ex)
        verdict = _make("Label", holder, text="")
        verdict.grid(row=0, column=1, padx=(6, 0))
        if tip:
            _qmark(holder, tip).grid(row=0, column=2, padx=(6, 0))

        def check(*_args: Any) -> None:
            value = var.get().strip()
            if allow_empty and not value:
                verdict.config(text=_L('unassigned'))
                return
            ok = (parser or _parse_combo)(value) is not None
            verdict.config(text="OK" if ok else _L('invalid or reserved (Ctrl+C/V/X…)'))

        try:
            var.trace_add("write", check)
        except Exception as ex:
            logger.debug("trace_add indisponible", exc_info=ex)
        check()
        self._depend([lab, entry], parent)
        self._bare = False
        self.last = entry
        self.row += 1

    def button(self, text: str, command) -> None:
        _make("Button", self.frame, text=text, command=command).grid(
            row=self.row, column=0, columnspan=4, sticky=tk.W, pady=(4, 0), padx=(self.pad(), 0)
        )
        self.row += 1

    def label(self, text: str):
        widget = _make("Label", self.frame, text=text, justify=tk.LEFT)
        widget.grid(row=self.row, column=0, columnspan=4, sticky=tk.W, padx=(self.pad(), 0))
        self.row += 1
        self._bare = False
        return widget

    def reset(self) -> None:
        """Remet les valeurs par defaut de CET onglet seulement (rien n'est enregistre avant OK)."""
        for name in self.names:
            try:
                _vars[name].set(_NAME_DEFAULT.get(name, 0))
            except (tk.TclError, KeyError):
                pass
        for key, default in self.strings.items():
            try:
                _svars[key].set(default)
            except (tk.TclError, KeyError):
                pass
        if self.stars:
            for c in STAR_CLASSES:
                _star_vars[c].set(1)

    def footer(self) -> None:
        """Pied d'onglet : bouton « Retablir les valeurs par defaut » (s'il y a des reglages)."""
        if not (self.names or self.strings or self.stars):
            return
        try:
            ttk.Separator(self.frame, orient="horizontal").grid(
                row=self.row, column=0, columnspan=4, sticky=tk.EW, pady=(14, 6))
        except Exception:
            pass
        self.row += 1
        bar = _make("Frame", self.frame)
        bar.grid(row=self.row, column=0, columnspan=4, sticky=tk.EW)
        hint = _make("Label", bar, text=_L('Default values of this tab only: the others do not change. Nothing is kept without OK.'))
        try:
            hint.configure(foreground=_HELP_FG, font=_small_font())
        except Exception:
            pass
        hint.pack(side=tk.LEFT)
        _make("Button", bar, text=_L('Restore default values'),
              command=self.reset).pack(side=tk.LEFT, padx=(12, 0))
        self.row += 1


def _readonly_text(parent, height: int = 18, width: int = 96):
    """Zone de texte selectionnable et copiable (Ctrl+C, Ctrl+A), non modifiable."""
    box = _make("Frame", parent)
    text = tk.Text(box, height=height, width=width, wrap="none")
    ys = ttk.Scrollbar(box, orient="vertical", command=text.yview)
    xs = ttk.Scrollbar(box, orient="horizontal", command=text.xview)
    text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
    text.grid(row=0, column=0, sticky="nsew")
    ys.grid(row=0, column=1, sticky="ns")
    xs.grid(row=1, column=0, sticky="ew")

    def guard(event):
        if event.state & 0x4 and event.keysym.lower() in ("c", "a"):
            return None
        if event.keysym in ("Left", "Right", "Up", "Down", "Prior", "Next", "Home", "End"):
            return None
        return "break"

    def select_all(_event=None):
        text.tag_add("sel", "1.0", "end-1c")
        return "break"

    text.bind("<Key>", guard)
    text.bind("<Control-a>", select_all)
    text.bind("<Control-A>", select_all)
    return box, text


def _build_prefs(parent) -> tk.Frame:
    outer = nb.Frame(parent)
    try:
        outer.columnconfigure(0, weight=1)
    except Exception:
        pass
    for key, name, _lo, _hi in _INT_SETTINGS:
        _vars[name] = tk.IntVar(value=_setting_int(key, _INT_DEFAULTS[key]))
    # 0.73.3 : disposition par vaisseau active -> les onglets montrent celle du vaisseau actuel
    # (avant, ils montraient les reglages generaux, que l'overlay ignorait : on reglait dans le vide)
    prof = S.layouts.get(S.ship_type) if _vars["shipprof"].get() and S.ship_type else None
    for key, short in (LAYOUT_KEYS.items() if prof else ()):
        if short in prof:
            try:
                _vars[INT_NAMES[key]].set(int(prof[short]))
            except (KeyError, tk.TclError, ValueError):
                pass
    from .scoring import star_refused
    off = star_refused()  # reprend l'ancienne option « seulement ravitaillables »
    for c in STAR_CLASSES:
        _star_vars[c] = tk.IntVar(value=0 if c in off else 1)
    for key in (K_NEXTKEY, K_DEADKEY, K_REPEATKEY):
        _svars[key] = tk.StringVar(value=_combo_text(key))
    _svars[K_MODROUTE] = tk.StringVar(value=_mods_text(K_MODROUTE, "Ctrl+Shift"))
    _svars[K_HONKKEY] = tk.StringVar(value=(_setting_str(K_HONKKEY, "") or "").strip())
    for key in (K_KEY_SCAN, K_KEY_OVL, K_KEY_ANALYSIS, K_KEY_EXPLORE, K_KEY_TARGET, K_KEY_HERE, K_KEY_DEST):
        _svars[key] = tk.StringVar(value=_extra_text(key))
    _svars[K_THEME] = tk.StringVar(value=_theme_label(
        _setting_str(K_THEME, DEFAULT_THEME)
        if _setting_str(K_THEME, DEFAULT_THEME) in THEMES else DEFAULT_THEME
    ))
    for ckey in COLOR_KEYS:
        _svars[K_COLOR[ckey]] = tk.StringVar(value=(_setting_str(K_COLOR[ckey], "") or "").strip())
    _svars[K_HOME] = tk.StringVar(value=(_setting_str(K_HOME, "Sol") or "Sol").strip())
    _svars[K_FOLD_KEYS] = tk.StringVar(value=(_setting_str(K_FOLD_KEYS, FOLD_KEYS_DEFAULT) or FOLD_KEYS_DEFAULT).strip())
    _svars[K_MODCOPY] = tk.StringVar(value=_mods_text(K_MODCOPY, "Ctrl"))
    _svars[K_MODBOXEL] = tk.StringVar(value=_mods_text(K_MODBOXEL, "Alt"))
    _svars[K_KILLKEY] = tk.StringVar(
        value=(_setting_str(K_KILLKEY, "") or "Ctrl+\u00b2").strip()
    )

    all_tabs: list[_Tab] = []
    tab_frames: dict[str, Any] = {}
    adv = _make("Frame", outer)          # mode avance : tous les onglets
    simple = _make("Frame", outer)       # mode simple : une page, l'essentiel
    book = _make("Notebook", adv)
    tabbed = hasattr(book, "add")
    if tabbed:
        book.grid(row=0, column=0, sticky=tk.NSEW)
    plain_row = [0]

    def new_tab(title: str) -> _Tab:
        if tabbed:
            frame = nb.Frame(book)
            book.add(frame, text=title)
            tab = _Tab(frame)
        else:
            frame = nb.Frame(adv)
            frame.grid(row=1 + plain_row[0], column=0, sticky=tk.W)
            plain_row[0] += 1
            tab = _Tab(frame)
            tab.title(title)
        tab_frames[title] = frame
        all_tabs.append(tab)
        return tab

    # ---- Sources
    t = new_tab("Sources")
    t.title(_L('FirstFinder {VERSION} - data sources').format(VERSION=VERSION))
    t.check(_L('Query EDSM'), "edsm")
    t.check(_L('Query Spansh'), "spansh")
    t.check(_L('Check candidates with EDAstro (route only)'), "edastro")
    t.title(_L('Partial systems: objects still to discover (all sources combined)'))
    t.check(_L('Undiscovered stars / planets (EDSM, Spansh, EDAstro)'), "f_bodies")
    t.check(_L('Surface scans: unidentified biological signals (Spansh)'), "f_surface")
    t.check(_L('Non-bio signals (geological, human, Thargoid…) on never-mapped planets (Spansh)'), "f_signals")
    t.check(_L('Never-mapped rings / asteroids (Spansh)'), "f_rings")
    t.note(
        _L('A system is suggested if at least one ticked box still has something.\nSurface, signals and rings: 1 more Spansh request per checked system (slower).\nSignals: Spansh does not know whether the planet was probed; without a species list, it is\ncounted as never mapped (estimate). Temporary sources (USS, wrecks)\nare listed by no database: only your FSS sees them.')
    )
    t.check(_L('Run the bubble automatically after each arrival'), "auto")
    t.field(_L('Bubble radius in ly (10-100, 50 recommended: EDSM limited to 50)'), "radius")
    t.field(_L('Max EDSM checks per bubble (20-800)'), "scanmax")
    t.field(_L('Route steps checked per plot (10-300)'), "lookups")

    # ---- Itineraire (0.71.0 : cinq sous-onglets au lieu d'une page de plus d'un ecran)
    it = new_tab(_L('Route'))
    it_book = _make("Notebook", it.frame)
    it_ok = hasattr(it_book, "add")
    if it_ok:
        it_book.grid(row=0, column=0, sticky=tk.NSEW)
    it_row = [1]

    def it_sub(title: str) -> _Tab:
        if it_ok:
            frame = nb.Frame(it_book)
            it_book.add(frame, text=title)
            tab = _Tab(frame)
        else:
            frame = nb.Frame(it.frame)
            frame.grid(row=it_row[0], column=0, sticky=tk.W)
            it_row[0] += 1
            tab = _Tab(frame)
            tab.title(title)
        all_tabs.append(tab)
        return tab

    t = it_sub(_L('Path'))
    t.title(_L('Jump-by-jump route'), tip=(
        _L('Fuel is simulated at each change: refuels happen on known scoopable stars (“REFUEL HERE”). Each route is saved in donnees/itineraires (More ▾ > Route history to replay it).')))
    t.check(_L('Enable the route to the destination'), "route",
            tip=_L('Destination bar, steps and detours in the FirstFinder window.'))
    t.check(_L("Plot the route with Spansh (your ship's range and fuel)"), "route_spansh",
            tip=_L('Exact plotter: range, fuel, neutrons. The mode (Auto, Fast, Economical, Neutrons), “FSD supercharged” and “Auto jump” are chosen in the FirstFinder window, under the destination.'), indent=1, parent="route")
    t.check(_L('Start from the route plotted in the galaxy map'), "route_game", indent=1, parent="route")
    t.check(_L('Replace steps with systems to discover'), "route_subst",
            tip=_L('A step is only replaced by something better: undiscovered, guessed boxel (missing from databases), no known body, then partial. Boxel not found in the game: the original step is targeted.'),
            indent=1, parent="route")
    t.check(_L('Only stars where I can scoop (KGBFOAM, red dwarfs included)'), "route_scooponly",
            tip=_L('Each step is replaced by a KGBFOAM star in range when there is one. Red dwarfs (M) are scoopable, even when Spansh does not know their star. Exception: a guessed boxel (unknown star) stays allowed if the fuel is enough without scooping there.'),
            indent=1, parent="route")
    t.check(_L('Copy the next system at each arrival'), "route_autocopy",
            tip=_L('Only without auto jump (auto jump types the name, without the clipboard). Shift+1 then pastes it into the galaxy map.'), indent=1, parent="route")
    t.title(_L('Detours'))
    t.field(_L('Extra jumps for discoveries'), "route_extra", "%",
            tip=_L('Spansh jumps almost at maximum range: a replacement without an extra jump is rare. With 20 %, a one-jump detour through a system to discover is added about every 5 jumps.'), parent="route")
    t.field(_L('Jumps prepared in advance'), "route_ahead", "sauts", parent="route")
    t.field(_L('Maximum detour per step'), "detour", "al", parent="route")
    t.field(_L('Maximum number of steps'), "stops", parent="route")
    t.field(_L('Minimum interest of a step'), "minscore", _L('out of 100'),
            tip=_L('Minimum relevance: higher = only the most interesting steps.'),
            parent="route")
    t.title(_L('Along the way'))
    t.check(_L('Look for guessed systems (boxels) and neutron stars'), "routescan",
            tip=_L('EDSM requests along the way.'), parent="route")
    t.check(_L('Go through neutron stars (next jump boosted)'), "neutron", parent="route")

    t = it_sub(_L('Accepted stars'))
    _star_filter_rows(t)

    t = it_sub(_L('Auto jump'))
    t.title(_L('Auto jump (the plugin targets the system in the galaxy map)'))
    t.check(_L('Ctrl+1…, Alt+1…, Ctrl+Shift+1… start auto jump to the chosen system'), "hk_target",
            tip=_L('Without opening the map yourself.'))
    t.field(_L('Delay after arrival'), "autotarget_delay", "s")
    t.field(_L('System search speed'), "autotarget_speed", "%",
            tip=_L('Too fast: the game answers “unknown system”. 400 at most recommended.'))
    t.field(_L('Speed of the other keys'), "autotarget_speed_val", "%",
            tip=_L('Flight, icons and confirmation.'))
    try:
        from .autotarget import binds_report
        t.title(_L('Game keys'), tip=(
            _L('Highway: enable “Use jet-cone boost” in the galaxy map route options so the game goes through neutron stars.')))
        t.label(binds_report())
    except Exception as ex:
        logger.debug("Rapport des touches indisponible", exc_info=ex)

    t = it_sub("Exploration")
    t.title(_L('Undiscovered systems (chances measured from your journals)'), tip=(
        _L('The game says “discovered” as soon as a player has sold the star, even without EDDN: near the bubble (under 5000 ly from Sol), ~1 % of systems with no known body are really pristine. The chances shown come from the distance to Sol, the system size (a, b better than d, e) and your arrivals (learnt at each jump).')))
    t.field(_L('Map: minimum distance from Sol'), "explore_min", "al")
    t.field(_L('Minimum chance for a detour with no known body'), "chance_min", "%")
    t.check(_L('Already discovered on arrival: copy the next candidate straight away'), "switch")

    t = it_sub(_L('Long distances'))
    t.title(_L('Neutron highway'), tip=(
        _L('The highway only gives the neutron stars to target, with the number of jumps between them: auto-targeting plots the route to the next one. No replacements with systems to discover and no fuel simulation in this mode: refuel on the way at scoopable stars.')))
    t.field(_L('Auto mode: highway beyond'), "highway_min", "al")
    t.field(_L('Spansh efficiency'), "highway_eff", "%",
            tip=_L('Lower = more detours through neutron stars.'))
    t.combo(_L('System for the “Back to the bubble” button'), K_HOME, lambda v: v.strip() or None, capture=False,
            default="Sol")

    # ---- Boxels
    t = new_tab("Boxels")
    t.title(_L('Names to test per boxel'))
    t.check(_L('Add guessed system names (boxel)'), "boxel")
    t.field(_L('Max intermediate numbers per boxel (0-20)'), "maxgaps")
    t.check(_L("Calculation range = ship's maximum range (unticked: set range)"), "boxrangemax")
    t.field(_L('Set range in ly (10-500)'), "boxrange")
    t.field(_L('Known numbers skipped in a row (1-10)'), "chain")
    t.check(_L('Route via boxel (priority over EDAstro)'), "boxelroute")
    t.check(_L('Check boxels in EDSM/Spansh/EDAstro before display'), "verify")
    t.field(_L('Max simultaneous checks (4-60)'), "verifymax")
    t.field(_L('Max boxel checks per hour (20-1000)'), "verifyhour")
    t.check(_L('Paste automatically into the galaxy map'), "autopaste")
    t.check(_L('Check the star of the plotted boxel: if not scoopable, move to the next'), "starcheck")
    t.check(_L('Confirm with Enter after pasting'), "pasteenter")
    t.check(_L('Type the text key by key instead of Ctrl+V (if pasting is ignored)'), "pastemode")
    t.note(
        _L("When an estimated number already exists in a database, the plugin moves to the\nnext number (up to the limit above) instead of stopping.\nWith a destination, “next” picks the boxel most in line.\nThe cursor must already be in the map's search field.\nStar check: paste a boxel, plot the route; the game shows the star\nclass. Scoopable: direct route. Otherwise: the next boxel is copied.\nPasting on its own: Settings > Experimental.")
    )

    # ---- Raccourcis
    t = new_tab(_L('Shortcuts'))
    t.title(_L('Global keyboard shortcuts (Windows)'))
    t.note(
        _L('Click in a field then press the combination you want (it fills in\nby itself). Backspace: default value. Works on AZERTY and QWERTY.')
    )
    t.check(_L('Enable the bubble system shortcuts (Modifier+1..{SHORTCUT})').format(SHORTCUT=MAX_SHORTCUT), "hotkeys")
    t.check(_L('Also add the numeric keypad (Num1..{SHORTCUT})').format(SHORTCUT=MAX_SHORTCUT), "numpad")
    t.check(_L('Ctrl+n also pastes into the game (otherwise: copy only)'), "ctrlpaste")
    t.check(_L("Active only in the ship's cockpit and in EDMC"), "hkscope")
    t.title(_L('Modifiers of the key groups 1..{SHORTCUT}').format(SHORTCUT=MAX_SHORTCUT))
    t.combo(_L('Bubble around the ship: no. 1..5'), K_MODCOPY, _parse_mods, True, "Ctrl")
    t.combo(_L('Boxels around me: no. 1..5'), K_MODBOXEL, _parse_mods, True, "Alt")
    t.combo(_L('Suggested route: step no. 1..5'), K_MODROUTE, _parse_mods, True, "Ctrl+Shift")
    t.note(_L('The three groups must use different modifiers.'))
    t.title(_L('Boxel keys'))
    t.note(
        _L('Default: the 3 bottom-left keys of the keyboard, AZERTY: W X C,\nQWERTY: Z X C (physical keys, whatever the layout).')
    )
    t.combo(_L('Next boxel: copy + paste'), K_NEXTKEY, None, False, DEFAULT_KEYS[K_NEXTKEY])
    t.combo(_L('Not found, then next'), K_DEADKEY, None, False, DEFAULT_KEYS[K_DEADKEY])
    t.combo(_L('Repeat the last name'), K_REPEATKEY, None, False, DEFAULT_KEYS[K_REPEATKEY])
    t.title(_L('Other functions (empty field = not assigned)'))
    t.combo(_L('Run the bubble around the ship'), K_KEY_SCAN, None, False, DEFAULT_EXTRA[K_KEY_SCAN], True, True)
    t.combo(_L('Show / hide the overlay'), K_KEY_OVL, None, False, DEFAULT_EXTRA[K_KEY_OVL], True, True)
    t.combo(_L('Copy the whole analysis'), K_KEY_ANALYSIS, None, False, DEFAULT_EXTRA[K_KEY_ANALYSIS], True, True)
    t.combo(_L('Map (destination outside the bubble)'), K_KEY_EXPLORE, None, False, DEFAULT_EXTRA[K_KEY_EXPLORE], True, True)
    t.combo(_L('Auto jump: target the next step now'), K_KEY_TARGET, None, False, DEFAULT_EXTRA[K_KEY_TARGET], True, True)
    t.combo(_L('Copy the current system (if needed)'), K_KEY_HERE, None, False, DEFAULT_EXTRA[K_KEY_HERE], True, True)
    t.combo(_L('Copy the final destination'), K_KEY_DEST, None, False, DEFAULT_EXTRA[K_KEY_DEST], True, True)
    t.title(_L('Diagnostics'))
    hk_status = t.label(_hotkey_status_text())
    t.button(_L('Refresh the diagnosis'), lambda: hk_status.config(text=_hotkey_status_text()))
    t.note(
        _L('Press a shortcut: the “received” counter should go up. Otherwise Windows\nrefused the combination (taken elsewhere) or the game runs as administrator\n(then run EDMC as administrator). Actions also show in the overlay.')
    )

    # ---- Overlay (sous-menus : la page est trop grande pour un seul ecran)
    ov = new_tab("Overlay")
    sub_book = _make("Notebook", ov.frame)
    sub_ok = hasattr(sub_book, "add")
    if sub_ok:
        sub_book.grid(row=0, column=0, sticky=tk.NSEW)
    sub_row = [1]

    def ov_sub(title: str) -> _Tab:
        if sub_ok:
            frame = nb.Frame(sub_book)
            sub_book.add(frame, text=title)
            tab = _Tab(frame)
        else:
            frame = nb.Frame(ov.frame)
            frame.grid(row=sub_row[0], column=0, sticky=tk.W)
            sub_row[0] += 1
            tab = _Tab(frame)
            tab.title(title)
        all_tabs.append(tab)
        return tab

    t = ov_sub(_L('General'))
    t.title(_L('In-game overlay'))
    t.check(_L('Show the overlay'), "overlay")
    t.check(_L('Built-in overlay, ED Outrider style (unticked: EDMCOverlay)'), "native")
    t.note(_L('Where to show it:'))
    t.check(_L("In the ship's cockpit (and the fighter's)"), "ovl_ship")
    t.check(_L('In the SRV'), "ovl_srv")
    t.check(_L('On foot (Odyssey)'), "ovl_foot")
    t.check(_L('Show in the galaxy map'), "ovl_gal")
    t.check(_L('Galaxy map: cards on the left, only while holding the unfold keys'), "gal_hold",
            tip=_L('The cards no longer hide the galaxy map icons: nothing is shown until you hold Ctrl, Alt or Shift (Overlay > Text, keys that unfold). Takes priority over the box above.'))
    t.check(_L('Show in the system map'), "ovl_sys")
    t.note(
        _L('Visible only in the cockpit itself, game in the foreground: hidden in panels,\nstation services and as soon as another window is active. Game in borderless window.')
    )

    t = ov_sub("Bio")
    t.title(_L('Bio of the system I am in (planets, species, values)'))
    t.note(_L('Where to show it (independent of the General tab boxes):'))
    t.check(_L("In the ship's cockpit"), "bio_ship")
    t.check(_L('In the SRV'), "bio_srv")
    t.check(_L('On foot'), "bio_foot")
    t.check(_L('In the system map'), "bio_sys")
    t.check(_L('In the galaxy map'), "bio_gal")
    t.check(_L('While scanning a planet (probes)'), "bio_saa")
    t.note(
        _L('Where the bubble is not ticked (General tab), only the bio is shown.')
    )
    t.check(_L('EDMC window: also show species details (otherwise one line)'), "win_bio_detail")
    t.title(_L('Surface mini radar (samples and path)'))
    t.check(_L('Show the mini radar'), "radar")
    t.note(_L('Where to show it (never in the system and galaxy maps):'))
    t.check(_L('In the ship, near the ground or while sampling'), "radar_ship")
    t.check(_L('In the SRV'), "radar_srv")
    t.check(_L('On foot'), "radar_foot")
    t.check(_L('Draw the path travelled'), "radar_track")
    t.check(_L('Heading up (unticked: north up)'), "radar_headup")
    t.note(
        _L('Square map centred on you. Each bio sample in progress is a numbered diamond,\nsurrounded by the genus minimum distance: red = too close, green = sampling possible.')
    )
    t.field(_L('Max display altitude in the ship (m)'), "radar_alt")
    t.field(_L('Half-width of the map in m (0 = automatic)'), "radar_range")
    t.field(_L('Background opacity in % (0 = invisible background, 100 = opaque)'), "radar_bg")
    t.field(_L('Size in pixels (120-500)'), "radar_size")
    t.field(_L('X position (negative = from the right edge of the game)'), "radar_x")
    t.field(_L('Y position from the top of the game'), "radar_y")

    t = ov_sub(_L('Text'))
    t.title(_L('Text shown in the overlay (the EDMC window is not affected)'))
    t.title(_L('Banners shown'))
    _banners_block(t)
    t.title(_L('Details'))
    t.check(_L('“FIRSTFINDER” title (EDMCOverlay mode)'), "o_title")
    t.check(_L('Shortcut shown in accent colour at the start of each line'), "o_short")
    t.check(_L('Arrival star on the system line'), "o_star")
    t.check(_L('FSS spectrum: capture of the bar when the FSS opens (pristine system) and line of the planet types present'), "fss_spectre")
    t.check(_L('Folded overlay: one line per card (fuel alert kept), unfolded while a key below is held'), "o_fold")
    t.combo(_L('Keys that unfold (separated by commas: Ctrl, Alt, Shift, Win, F1, Num0, A…)'), K_FOLD_KEYS, _parse_fold_keys, capture=False)
    t.note(
        _L('Type the keys on the keyboard, separated by commas (e.g. Ctrl, Alt, Shift, F1).\nOne key per entry, without “+”: Ctrl+A is refused. Holding one is enough.\nAllowed keys: Ctrl, Alt, Shift (or Maj), Win, F1 to F24, Num0 to Num9, a letter\nor a digit, Space, Tab, Enter, Up, Down, Left, Right, Ins, Del, Home,\nEnd, PgUp, PgDn, NumPlus, NumMinus, NumMul, NumDiv, ².\n“OK” on the right of the field = valid entry; otherwise, Ctrl, Alt, Shift is used.')
    )
    t.check(_L('Compact text (short details)'), "compact")
    t.field(_L('Lines per section (1-5)'), "results")

    # 0.73.4 (auteur) : onglets Vertical et Horizontal fusionnes en « Position » ; la premiere
    # ligne choisit la disposition, seuls les reglages de la disposition choisie s'affichent
    t = ov_sub("Position")
    t.title(_L('Card layout'))
    pick = _make("Frame", t.frame)
    pick.grid(row=t.row, column=0, columnspan=4, sticky=tk.W)
    t.row += 1
    t.names.append("horiz")
    boxes = {}
    for mode in (0, 1):
        box = _make("Frame", t.frame)
        box.grid(row=t.row, column=0, columnspan=4, sticky=tk.W)
        boxes[mode] = box
    t.row += 1

    def show_mode() -> None:
        try:
            on = 1 if _vars["horiz"].get() else 0
        except tk.TclError:
            on = 1
        boxes[on].grid()
        boxes[1 - on].grid_remove()

    for value, text in ((0, _L('Vertical: stacked cards, wherever you want on the screen')),
                        (1, _L('Horizontal: cards side by side, at the top of the screen'))):
        _make("Radiobutton", pick, text=text, value=value, variable=_vars["horiz"],
              command=show_mode).pack(anchor=tk.W)

    def offsets(sub: _Tab, mode: str, where: str) -> None:
        """Decalage de chaque bloc : petit tableau Bloc / X / Y au lieu de 8 lignes."""
        sub.title(_L('Offset of each card from its place {where}').format(where=where))
        grid = _make("Frame", sub.frame)
        grid.grid(row=sub.row, column=0, columnspan=4, sticky=tk.W)
        sub.row += 1
        for col, head in ((1, "X"), (2, "Y")):
            _make("Label", grid, text=head).grid(row=0, column=col, padx=4)
        for r, blk in enumerate(BLOCKS, 1):
            _make("Label", grid, text=BLOCK_LABELS[blk]).grid(row=r, column=0, sticky=tk.W)
            for col, axis in ((1, "x"), (2, "y")):
                name = f"blk_{mode}_{blk}_{axis}"
                _make("Entry", grid, textvariable=_vars[name], width=6).grid(
                    row=r, column=col, padx=4, pady=1)
                t.names.append(name)
        sub.note(_L('In pixels. Negative: to the left / up. 0 = default place.'))

    tv = _Tab(boxes[0])
    tv.title(_L('Position (pixels from the top left corner of the game window)'))
    tv.field(_L('X position'), "nx")
    tv.field(_L('Y position'), "ny")
    offsets(tv, "v", _L('in the stack'))
    th = _Tab(boxes[1])
    th.title(_L('Position at the top of the screen'))
    th.field(_L('Alignment (0 left, 1 centre, 2 right)'), "halign")
    th.field(_L('X offset from the alignment (negative = to the left)'), "hnx")
    th.field(_L('Y position from the top of the game'), "hny")
    offsets(th, "h", _L('in the row'))
    t.names.extend(tv.names + th.names)
    t.note(_L('Each layout keeps its own position: you can set both, then switch.'))
    show_mode()

    t = ov_sub(_L('Theme'))
    t.title(_L('Theme (colours and card look)'))
    _make("Label", t.frame, text=_L('Elite Dangerous theme')).grid(row=t.row, column=0, sticky=tk.W)

    def apply_theme_look(_event=None) -> None:
        """Le theme choisi remplit aussi les champs d'apparence s'il en definit."""
        for key, value in THEME_LOOKS.get(_theme_key(_svars[K_THEME].get()), {}).items():
            try:
                _vars[INT_NAMES[key]].set(value)
            except (KeyError, tk.TclError) as ex:
                logger.debug("Apparence du theme ignoree", exc_info=ex)

    try:
        theme_box = ttk.Combobox(
            t.frame, textvariable=_svars[K_THEME], values=[_theme_label(k) for k in THEMES], state="readonly", width=32
        )
        theme_box.grid(row=t.row, column=1, sticky=tk.W)
        theme_box.bind("<<ComboboxSelected>>", apply_theme_look)
    except Exception as ex:
        logger.debug("Combobox indisponible", exc_info=ex)
    t.row += 1
    t.note(
        _L('“FirstFinder” also sets the look below (panel, dark background, margin 0,\ndetail under the name...). The other themes only change the colours.')
    )
    t.title(_L('Card look'))
    t.field(_L('Text size in % (60-200)'), "ovscale")
    t.field(_L('Opacity in % (40-100)'), "ovalpha")
    t.field(_L('FIXED card width, in pixels (0 = by text; text that is too long wraps)'), "cardw")
    t.field(_L('Maximum card width if the fixed width is 0, in pixels (0 = automatic)'), "maxw")
    t.field(_L('Margin between the text and the card edge, in pixels (0-40)'), "pady")
    t.check(_L('Details (grey text) under the name, from the shortcut'), "detailbelow")
    t.title(_L('Colours'))
    t.note(_L('Custom colours (#rrggbb, empty = theme colour):'))
    for ckey in COLOR_KEYS:
        t.combo(COLOR_LABELS[ckey], K_COLOR[ckey],
                lambda v: v if re.fullmatch(r"#[0-9a-fA-F]{6}", v) else None, False, "", False, True)
    t.button(_L('Overlay preview (12 s)'), _preview_overlay)

    t = ov_sub(_L('Ship'))
    t.title(_L('Layout per ship (the cockpit differs from ship to ship)'))
    t.check(_L('Use a saved layout for each ship'), "shipprof")

    def ship_text() -> str:
        ship = S.ship_type or _L('unknown (switch ship or restart the game)')
        saved = _L('layout saved') if S.ship_type in S.layouts else _L('no layout saved')
        return _L('Current ship: {ship} - {saved}').format(ship=ship, saved=saved)

    ship_label = t.label(ship_text())

    def save_layout() -> None:
        if not S.ship_type:
            return
        try:
            S.layouts[S.ship_type] = {
                short: int(_vars[INT_NAMES[key]].get()) for key, short in LAYOUT_KEYS.items()
            }
        except (tk.TclError, ValueError) as ex:
            logger.debug("Layout save failed", exc_info=ex)
            return
        _save_layouts()
        S.native_dirty = True
        ship_label.config(text=ship_text())

    def forget_layout() -> None:
        S.layouts.pop(S.ship_type, None)
        _save_layouts()
        S.native_dirty = True
        ship_label.config(text=ship_text())

    t.button(_L('Save the positions, mode and size of the tabs for this ship'), save_layout)
    t.button(_L("Forget this ship's layout"), forget_layout)
    t.note(
        _L('Saves: mode, size, width, position and offsets of both modes.\nSet the Position and Theme tabs first, then click.')
    )


    # ---- A decouvrir (1.2.27, demande de l'auteur) : filtres de la carte « À découvrir près de toi »
    t = new_tab(_L('To discover'))
    t.title(_L('“To discover near you” card: what to show'))
    t.check(_L('○ Undiscovered systems (known to the databases, never claimed)'), "td_undisc")
    t.check(_L('◐ Partial systems (planets, bio or rings left to scan)'), "td_partial")
    t.check(_L('★ Guessed names unknown to the databases (Alt+1…)'), "td_guess")
    t.check(_L('● Black holes'), "td_bh")
    # 1.2.46 (demande de l'auteur) : non decouverts, deja decouverts, ou les deux (cocher les deux)
    t.check(_L('undiscovered ones (unknown to the databases)'), "td_bh_new", indent=1, parent="td_bh")
    t.check(_L('already discovered (grey, nearest within 500 ly)'), "td_bh_known", indent=1, parent="td_bh")
    t.check(_L('✦ Wolf-Rayet stars'), "td_wr")
    t.check(_L('undiscovered ones (unknown to the databases)'), "td_wr_new", indent=1, parent="td_wr")
    t.check(_L('already discovered (grey, nearest within 500 ly)'), "td_wr_known", indent=1, parent="td_wr")
    t.check(_L('◇ Probable black holes / Wolf-Rayet (f, g, h boxels within the range below)'), "td_prob",
            tip=_L('The mass letter of a system name (a to h) gives the size of its main star. Black holes are mostly in e, f, g boxels, Wolf-Rayet in h boxels. Guessed names of the nearest f, g, h boxels, unknown to the databases, are shown as “probable” with an approximate distance (centre of the boxel). Target one (Alt+1…): the game gives the real star.'))
    t.field(_L('Range of the probables in ly (100-1000)'), "td_prob_ly", indent=1, parent="td_prob")
    t.check(_L('Automatic range (the value above becomes the maximum)'), "td_prob_auto", indent=1, parent="td_prob",
            tip=_L('Starts at 500 ly, grows by 100 ly every 30 s while the database checks are idle, and shrinks (down to 300 ly) when they are overloaded (many names waiting, or Spansh paused).'))
    t.check(_L('Only black holes and Wolf-Rayet (hide everything else)'), "td_only")
    t.note(_L('Black holes and Wolf-Rayet always come first. Undiscovered ones are in no database:\nonly the game sees them, when a system is targeted (Alt+1…, auto jump, by hand)\nor is on the route plotted in the galaxy map. Tip: in the galaxy map, filter the stars by type.'))
    t.title(_L('Sounds'))
    t.check(_L('Sound when a new black hole is spotted (low note falling)'), "snd_bh")
    t.check(_L('Sound when a new Wolf-Rayet is spotted (two bright notes rising)'), "snd_wr")
    t.note(_L('Once per star. Volume: Sounds tab.'))

    # ---- Points d'interet du systeme actuel (0.69.0, demande de l'auteur)
    t = new_tab(_L('Points of interest'))
    t.title(_L('“Worth a look” card: what is worth the detour in the current system'))
    t.check(_L('Show the “Worth a look” card (right of the system card)'), "poi")
    t.check(_L("In the ship's cockpit"), "poi_ship")
    t.check(_L('In the system map'), "poi_sysmap")
    t.check(_L('Soft sound when a must-see site appears (Guardian, Thargoid, Titan, non-human signal, stellar phenomenon)'), "poi_snd")
    t.note(
        _L('Folded: only the best point. Unfolded (unfold key held): all points.\nA point disappears once you have been there: approach to the planet, probe, landing,\nsupercruise exit on the body or arrival at the signal.')
    )
    t.note(_L('A must-see site (★★★) stays, marked “here”, until you leave its planet.'))
    t.title(_L('What is detected'))
    t.check(_L('1) System signals: notable stellar phenomena, non-human signals,'), "poi_sys")
    t.note(
        _L('     high grade emissions, megaships, installations, listening posts...\n     Combat and distress signals are never shown.')
    )
    t.check(_L('     also degraded and encoded emissions (common materials)'), "poi_mats")
    t.check(_L('2) Signals on planets: Guardian, Thargoid, geology, human sites'), "poi_surf")
    t.check(_L('3) Remarkable planets, among:'), "poi_plan")
    t.check(_L('     rare and terraformable worlds (earth-like, water, ammonia), with their value'), "poi_rare")
    t.check(_L('     ringed planets'), "poi_rings")
    t.check(_L('     moons of moons'), "poi_moon")
    t.check(_L('     very tight orbits, nearly colliding bodies (twin stars too)'), "poi_close")
    t.check(_L('     fast rotation (under 2 h)'), "poi_fast")
    t.check(_L('     landable planets with an atmosphere'), "poi_atmo")
    t.check(_L('     high gravity (2.5 g and above, landable planets)'), "poi_grav")
    t.check(_L('4) Rare stars: black hole, neutron, Wolf-Rayet, carbon, white dwarf, giants'), "poi_star")
    t.check(_L('5) Already known systems: also use the bodies known to Spansh (before the FSS)'), "poi_spansh")
    t.note(
        _L('Unticked: only what you scanned yourself (game journal).')
    )

    # ---- Detecteur de decouverte
    t = new_tab(_L('Sounds'))
    t.title(_L('Discovery sounds'))
    t.check(_L('Little sound when the FSS finds bio on a planet'), "snd_bio")
    t.check(_L('Little sound (two drops) when an earth-like, water or ammonia world is scanned'), "snd_world")
    t.field(_L('Sound volume, in % (0-100)'), "snd_vol")
    # ---- Experimental (1.1.39, choix de l'auteur : version hors registre, comme ED Outrider)
    t = new_tab(_L('Experimental'))
    t.title(_L('Experimental options: at your own risk'))
    t.help(EXP_WARNING, indent=0)
    t.help(_L('They only save time: everything else in FirstFinder works without them.'), indent=0)
    t.title(_L('Auto jump'))
    t.check(_L('After each arrival, target the next step in the galaxy map'), "autotarget",
            tip=_L('Opens the map, searches for the system, plots the route and closes. The “Auto jump” button of the FirstFinder window does the same. Delay and speeds: Route > Auto jump.'))
    t.check(_L('Boxel not found: try the next names in the map (up to 15)'), "boxel_hunt",
            tip=_L('With Alt+1…: if the game does not know the guessed name, the next one is tried without closing the map. Unticked: a single try.'))
    t.check(_L('Star not scoopable: paste the next boxel into the map straight away'), "starpaste",
            tip=_L('With “Check the star of the plotted boxel” (Boxels tab): when the plotted system has a non-scoopable star, the next boxel is pasted (Ctrl+V, then Enter if ticked) into the map search field. Unticked: it is only copied, you paste it yourself.'))
    t.title(_L('Automatic discovery scanner (once per system)'))
    t.check(_L('Fire the scanner on arrival in each system'), "honk")
    t.combo(
        _L('Scanner key (your keyboard key in the game)'), K_HONKKEY,
        lambda v: _parse_combo(v, allow_bare=True), False, "", True, True, True,
    )
    t.note(
        _L("Where to find this key: the game has no “scanner” command. The scanner is a\nmodule placed in a fire group and is triggered with Primary fire or Secondary fire.\nIn the game: Options > Controls > Ship controls > Weapons > Primary fire (or\nSecondary fire, whichever triggers the scanner). Keep the joystick button in\nthe 1st slot and put a free KEYBOARD key in the 2nd slot (e.g. Insert, End), then enter\nthe same key here. The plugin cannot simulate a joystick button.\nThe plugin switches the HUD to analysis mode if needed (KEYBOARD key “HUD mode”),\nand goes back to the scanner's fire group once it has seen it work.")
    )
    t.field(_L('Key hold time in seconds (1-10)'), "honkhold")
    t.field(_L('Delay after arrival in seconds (0-30)'), "honkdelay")
    t.note(
        _L("The plugin presses your key and holds it, once per system. The time is\na maximum: the key is released as soon as the game confirms the scan (often 1 to 3 s).\nA message then says after how many seconds and why it was released.\nIt only does it: in supercruise (weapons ignored), in the ship's cockpit,\nwith no panel or map open, game in the foreground. The key is released as soon as\none of these conditions changes, at each new jump, or after the scan.")
    )
    t.note(
        _L('If the scanner was already used by hand in the system, nothing is sent.\nNothing either in a system you already discovered (read from all your journals).\nEmpty field = function off. Disabled by default.')
    )
    t.title(_L('Automatic FSS'))
    t.check(_L('After the scanner, open the FSS by itself to read the spectrum (planet types), then close it'), "fss_auto")
    t.note(
        _L('Undiscovered systems, or known ones with bodies missing from the databases, before auto jump. You need a KEYBOARD key for\n“Open FSS” in the game (Options > Controls > Ship controls > Full\nSpectrum System Scanner mode). The game only opens the FSS at zero throttle: the plugin first presses\n“Set speed to 0%” (KEYBOARD key needed, Ship\ncontrols > Flight throttle), then puts the throttle back to 100% when leaving (“Set speed to\n100%”, KEYBOARD key too). With a throttle, move it to take back control.\nAlso needs “FSS spectrum” ticked in Overlay.')
    )

    t.title(_L('Emergency close of Elite Dangerous'))
    t.check(_L('Enable the emergency close (two presses within 5 s)'), "kill")
    t.combo(_L('Close key (² = key below Esc on AZERTY)'), K_KILLKEY, None, False, "Ctrl+\u00b2")
    t.note(
        _L('Active everywhere in the game (ship, SRV, on foot, maps, menus) and in EDMC,\neven when the other shortcuts are limited to the cockpit.\nRefused in combat or interdiction against another player (“combat logging”,\npunished by Frontier). Against an NPC, or if the game is frozen, it stays allowed.\nLimit: during an interdiction, the game only says a player is involved at the end\n(or if you targeted them before); the plugin cannot know earlier.')
    )

    # ---- Expert (0.71.0) : requetes et mode EDMCOverlay de secours, inutiles a un debutant
    t = new_tab("Expert")
    t.title(_L('Request limits (avoids 503 / 429 errors)'))
    t.field(_L('EDSM: max requests per minute (5-240, 10 recommended)'), "rl_edsm")
    t.field(_L('Spansh: max requests per minute (5-240)'), "rl_spansh")
    t.field(_L('EDAstro: max requests per minute (5-240)'), "rl_edastro")
    t.field(_L('Minimum gap between two requests, in 1/10 s (2-100)'), "rl_gap")
    t.note(
        _L('All requests go through a common limiter. After a\n429/500/502/503/504 error, the server concerned is paused (30 s, then 60 s,\n120 s... up to 15 min) without retrying. A system recognised once by a\ndatabase is never asked again.')
    )
    t.title(_L('EDSM recommendations'))
    t.note(
        _L('EDSM is behind Cloudflare: it no longer announces its quota and cuts off quickly (429/503).\n- EDSM at 10 requests/min (above ~20/min, frequent pauses).\n- 50 ly bubble radius recommended: the EDSM sphere is limited to 50 ly.\n- At most 25 EDSM body requests per analysis, 120 s between two auto analyses.\n- EDMC and other plugins (e.g. Canonn) also use EDSM on your connection:\n  if pauses come back often, lower the EDSM rate further (e.g. 6).')
    )
    t.title(_L('Server status'))
    net_status = t.label("\n".join(LIMITER.describe()))
    t.button(
        _L('Refresh'), lambda: net_status.config(text="\n".join(LIMITER.describe()))
    )
    t.title(_L('EDMCOverlay mode (fallback, if the built-in overlay is unticked)'))
    t.field(_L('Horizontal position X (0 = left)'), "x")
    t.field(_L('Vertical position Y (0 = top)'), "y")
    t.field(_L('Line spacing (6-40)'), "linesp")
    t.check(_L('Larger text'), "big")
    t.check(_L('Panel: title, rules, side bar, aligned columns'), "skin")
    t.check(_L('Dark panel background (opaque)'), "skinbg")
    t.field(_L('Character width calibration'), "charw", "1/10",
            tip=_L('Overlapping columns: increase the calibration.'))

    # ---- Aide
    t = new_tab(_L('Help'))
    t.title(_L('Plugin functions and shortcuts (updated with your settings)'))
    help_box, help_text = _readonly_text(t.frame, height=22)
    help_box.grid(row=t.row, column=0, columnspan=2, sticky=tk.NSEW)
    t.row += 1
    help_text.insert("1.0", _help_text())

    def refresh_help() -> None:
        help_text.delete("1.0", "end")
        help_text.insert("1.0", _help_text())

    t.button(_L('Refresh'), refresh_help)

    # ---- Analyse
    t = new_tab(_L('Analysis'))
    t.title(_L('Analysis in progress (selectable, Ctrl+C) - filters'))
    fvars: dict[str, Any] = {
        "text": tk.StringVar(value=""), "vstate": tk.StringVar(value=_L('all')),
        "level": tk.StringVar(value=_L('all levels')), "maxdist": tk.StringVar(value=""),
        "limit": tk.StringVar(value=""),
    }
    secvars = {key: tk.IntVar(value=1) for key, _label in ANALYSIS_SECTIONS}
    cache: dict[str, Any] = {"data": None}

    def current_filters() -> dict[str, Any]:
        def number(name: str) -> float:
            try:
                return max(0.0, float(str(fvars[name].get()).replace(",", ".") or 0))
            except ValueError:
                return 0.0
        return {
            "sections": {k for k, v in secvars.items() if v.get()},
            "text": fvars["text"].get(), "vstate": fvars["vstate"].get(),
            "level": fvars["level"].get(), "maxdist": number("maxdist"),
            "limit": int(number("limit")),
        }

    def render(*_args: Any) -> None:
        if cache["data"] is None:
            return
        text.delete("1.0", "end")
        text.insert("1.0", _analysis_text(cache["data"], current_filters()))

    def refresh_text() -> None:
        cache["data"] = _analysis_data()
        render()

    fsec = _make("Frame", t.frame)
    fsec.grid(row=t.row, column=0, columnspan=2, sticky=tk.W)
    for i, (key, label) in enumerate(ANALYSIS_SECTIONS):
        _make("Checkbutton", fsec, text=label, variable=secvars[key], command=render).grid(
            row=0, column=i, padx=(0, 6)
        )
    t.row += 1
    fbar = _make("Frame", t.frame)
    fbar.grid(row=t.row, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
    _make("Label", fbar, text=_L('Contains:')).grid(row=0, column=0)
    _make("Entry", fbar, textvariable=fvars["text"], width=16).grid(row=0, column=1, padx=(2, 8))
    _make("Label", fbar, text=_L('Max distance (ly):')).grid(row=0, column=2)
    _make("Entry", fbar, textvariable=fvars["maxdist"], width=5).grid(row=0, column=3, padx=(2, 8))
    _make("Label", fbar, text=_L('Max lines:')).grid(row=0, column=4)
    _make("Entry", fbar, textvariable=fvars["limit"], width=5).grid(row=0, column=5, padx=(2, 0))
    t.row += 1
    fbar2 = _make("Frame", t.frame)
    fbar2.grid(row=t.row, column=0, columnspan=2, sticky=tk.W, pady=(2, 0))
    _make("Label", fbar2, text=_L('Boxels:')).grid(row=0, column=0)
    for col, (name, values) in enumerate((
        ("vstate", [_L('all'), _L('unknown only'), _L('not checked'), _L('pending')]),
        ("level", [_L('all levels'), _L('high'), _L('medium'), _L('low')]),
    )):
        if col == 1:
            _make("Label", fbar2, text=_L('Systems, relevance:')).grid(
                row=0, column=2, padx=(8, 0)
            )
        try:
            combo = ttk.Combobox(
                fbar2, textvariable=fvars[name], values=values, state="readonly", width=12
            )
            combo.grid(row=0, column=1 + col * 2 + (1 if col else 0), padx=(2, 0))
            combo.bind("<<ComboboxSelected>>", render)
        except Exception as ex:
            logger.debug("Combobox indisponible", exc_info=ex)
    for key in ("text", "maxdist", "limit"):
        try:
            fvars[key].trace_add("write", render)
        except Exception as ex:
            logger.debug("trace_add indisponible", exc_info=ex)
    t.row += 1

    box, text = _readonly_text(t.frame)
    box.grid(row=t.row, column=0, columnspan=2, sticky=tk.NSEW)
    t.row += 1

    def copy_all() -> None:
        text.clipboard_clear()
        text.clipboard_append(text.get("1.0", "end-1c"))

    def copy_selection() -> None:
        try:
            chosen = text.get("sel.first", "sel.last")
        except tk.TclError:
            return
        text.clipboard_clear()
        text.clipboard_append(chosen)

    def reset_filters() -> None:
        fvars["text"].set("")
        fvars["maxdist"].set("")
        fvars["limit"].set("")
        fvars["vstate"].set(_L('all'))
        fvars["level"].set(_L('all levels'))
        for var in secvars.values():
            var.set(1)
        render()

    bar = _make("Frame", t.frame)
    bar.grid(row=t.row, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))
    _make("Button", bar, text=_L('Refresh'), command=refresh_text).grid(row=0, column=0)
    _make("Button", bar, text=_L('Copy all'), command=copy_all).grid(
        row=0, column=1, padx=(4, 0)
    )
    _make("Button", bar, text=_L('Copy the selection'), command=copy_selection).grid(
        row=0, column=2, padx=(4, 0)
    )
    _make("Button", bar, text=_L('Reset the filters'), command=reset_filters).grid(
        row=0, column=3, padx=(4, 0)
    )

    def dev_report() -> None:
        report = _dev_report()
        text.delete("1.0", "end")
        text.insert("1.0", report)
        text.clipboard_clear()
        text.clipboard_append(report)

    _make("Button", bar, text=_L('Developer report'), command=dev_report).grid(
        row=0, column=4, padx=(4, 0)
    )
    refresh_text()

    # ---- Pied « Retablir » de chaque onglet, page simple, bandeau Simple / Avance (0.71.0)
    for tab in all_tabs:
        tab.footer()

    def open_help() -> None:
        show("avance")
        if tabbed and "Aide" in tab_frames:
            try:
                book.select(tab_frames["Aide"])
            except Exception as ex:
                logger.debug("Onglet Aide introuvable", exc_info=ex)

    _build_simple(simple, open_help)
    show = _mode_banner(outer, simple, adv)
    show(_setting_str(K_PREFS_MODE, "simple") or "simple")
    return outer


SUPPORT_URL = "https://ko-fi.com/firstfinder"  # 1.2.16
K_PREFS_MODE = "firstfinder_prefs_mode"   # « simple » (defaut) ou « avance »


def _mode_banner(outer, simple, adv):
    """Bandeau graphite a bord cyan (theme overlay) avec le choix Simple / Avance.
    Retourne show(mode) : affiche la page du mode et memorise le choix tout de suite."""
    bar = tk.Frame(outer, background=_INK)
    bar.grid(row=0, column=0, sticky=tk.EW, padx=0, pady=(0, 8))
    tk.Frame(bar, background=_CYAN, width=3).pack(side=tk.LEFT, fill=tk.Y)
    name = tk.Label(bar, text="FirstFinder", background=_INK, foreground=_CYAN)
    f = _bold_font()
    if f is not None:
        name.configure(font=f)
    name.pack(side=tk.LEFT, padx=(10, 6), pady=6)
    tk.Label(bar, text=VERSION, background=_INK, foreground="#6d8a91").pack(side=tk.LEFT)
    # 1.2.16 : lien de soutien (choix de l'auteur), seulement ici
    support = tk.Label(bar, text=_L('♥ Support'), background=_INK, foreground="#ff7a9c", cursor="hand2")
    support.pack(side=tk.LEFT, padx=(10, 0))

    def open_support(_event=None) -> None:
        try:
            import webbrowser
            webbrowser.open(SUPPORT_URL)
        except Exception as ex:
            logger.debug("Lien de soutien non ouvert", exc_info=ex)

    support.bind("<Button-1>", open_support)
    support._ff_bulle = _tip(support, _L('FirstFinder is free. A donation helps keep development going.'))
    hint = tk.Label(bar, text="", background=_INK, foreground="#8fb0b7")
    hint.pack(side=tk.LEFT, padx=(14, 0))
    seg = tk.Frame(bar, background=_CYAN)   # cadre cyan de 1 px autour des deux boutons
    seg.pack(side=tk.RIGHT, padx=10, pady=5)
    btns: dict[str, tk.Label] = {}
    hints = {
        "simple": _L('The essential settings. Everything else is in advanced mode.'),
        "avance": _L('All settings, sorted by topic. Hover over a “?” for the explanation.'),
    }

    def show(mode: str) -> None:
        mode = "avance" if mode == "avance" else "simple"
        (adv if mode == "simple" else simple).grid_remove()
        (simple if mode == "simple" else adv).grid(row=1, column=0, sticky=tk.NSEW)
        for key, b in btns.items():
            on = key == mode
            b.configure(background=_CYAN if on else _INK, foreground=_INK if on else "#9fc6cd")
            if f is not None:
                b.configure(font=f if on else "TkDefaultFont")
        hint.configure(text=hints[mode])
        try:
            config.set(K_PREFS_MODE, mode)
        except Exception as ex:
            logger.debug("Mode des reglages non memorise", exc_info=ex)

    for i, (key, label) in enumerate((("simple", "Simple"), ("avance", _L('Advanced')))):
        b = tk.Label(seg, text=label, padx=12, pady=2, cursor="hand2")
        b.grid(row=0, column=i, padx=(1 if i == 0 else 0, 1), pady=1)
        b.bind("<Button-1>", lambda _e, k=key: show(k))
        btns[key] = b
    return show


def _mods_human(key: str, default: str) -> str:
    return _mods_text(key, default).replace("Shift", _L('Shift'))


def _build_simple(frame, open_help) -> None:
    """Page du mode simple : une quinzaine de reglages en langage courant.
    Memes variables que le mode avance : basculer ne change aucune valeur."""
    t = _Tab(frame)
    t.title(_L('What you are looking for'))
    t.check(_L('Systems and planets nobody has discovered yet'), "f_bodies")
    t.check(_L('Never-mapped bio (plants and bacteria to sample)'), "f_surface")
    t.check(_L('Signals on never-visited planets (geology, sites, Guardian…)'), "f_signals")
    t.check(_L('Never-mapped rings'), "f_rings")
    t.help(_L('Each extra box needs more online searches: results come a little more slowly.'), indent=0)

    t.title(_L('In-game display'))
    t.check(_L('Show FirstFinder over the game'), "overlay")
    _radio_row(t, _L('Layout'), "horiz",
               ((1, _L('Side by side, at the top of the screen')), (0, _L('Stacked, on the left'))), parent="overlay")
    _scale_row(t, _L('Text size'), "ovscale", 60, 200, "%", parent="overlay")
    fold = (_svars[K_FOLD_KEYS].get() or FOLD_KEYS_DEFAULT).replace(", ", ",").split(",")
    fold = [k.strip() for k in fold if k.strip()]
    fold = [_L("Shift") if k.strip().lower() == "maj" else k for k in fold]  # affichage seulement
    keys = ", ".join(fold[:-1]) + _L(" or ") + fold[-1] if len(fold) > 1 else (fold[0] if fold else "Ctrl")
    t.help(_L('Hold {keys} to see the full details in the game.').format(keys=keys))
    t.check(_L('Galaxy map: cards on the left, only while holding the unfold keys'), "gal_hold",
            parent="overlay")
    t.title(_L('Banners shown'))
    _banners_block(t, parent="overlay")

    t.title(_L('Route to a destination'))
    t.check(_L('Suggest a jump-by-jump route'), "route")
    _radio_row(t, _L('Detours through systems to discover'), "route_extra",
               ((0, _L('None')), (20, _L('A few')), (50, _L('Many'))), parent="route")
    t.check(_L('Only go through stars where I can scoop fuel'), "route_scooponly",
            parent="route")
    t.check(_L('Copy the next system at each arrival, ready to paste into the galaxy map'),
            "route_autocopy", parent="route")

    t.title(_L('Sounds'))
    row2 = _make("Frame", frame)
    row2.grid(row=t.row, column=0, columnspan=4, sticky=tk.W, padx=(t.pad(), 0))
    t.row += 1
    _make("Checkbutton", row2, text=_L('Sound when I find bio'),
          variable=_vars["snd_bio"], width=30, anchor=tk.W).pack(side=tk.LEFT)
    _make("Label", row2, text="Volume").pack(side=tk.LEFT, padx=(6, 4))
    _make("Scale", row2, variable=_vars["snd_vol"], from_=0, to=100, orient=tk.HORIZONTAL,
          length=140, resolution=5, showvalue=False).pack(side=tk.LEFT)
    _make("Label", row2, textvariable=_vars["snd_vol"]).pack(side=tk.LEFT, padx=(8, 0))
    _make("Label", row2, text="%").pack(side=tk.LEFT, padx=(2, 0))

    t.title(_L('Shortcuts to know'))
    grid = _make("Frame", frame)
    grid.grid(row=t.row, column=0, columnspan=4, sticky=tk.W, padx=(18, 0))
    t.row += 1
    target = (_svars[K_KEY_TARGET].get() or "").replace("Shift", _L("Shift")) or _L('not assigned')
    rows = (
        (f"{_mods_human(K_MODCOPY, 'Ctrl')}+1{_L(' to ')}{MAX_SHORTCUT}", _L('copy a system to discover around you')),
        (f"{_mods_human(K_MODBOXEL, 'Alt')}+1{_L(' to ')}{MAX_SHORTCUT}", _L('copy a guessed system close by (boxel)')),
        (target, _L('target the next route step right now')),
    )
    for r, (key, what) in enumerate(rows):
        k = _make("Label", grid, text=key)
        if _bold_font() is not None:
            k.configure(font=_bold_font())
        k.grid(row=r, column=0, sticky=tk.W, padx=(0, 16))
        _make("Label", grid, text=what).grid(row=r, column=1, sticky=tk.W)
    try:
        ttk.Separator(frame, orient="horizontal").grid(
            row=t.row, column=0, columnspan=4, sticky=tk.EW, pady=(14, 6))
    except Exception:
        pass
    t.row += 1
    bar = _make("Frame", frame)
    bar.grid(row=t.row, column=0, columnspan=4, sticky=tk.EW)
    hint = _make("Label", bar, text=_L('Switching to advanced mode changes no value: all settings are there, sorted by topic.'))
    try:
        hint.configure(foreground=_HELP_FG, font=_small_font())
    except Exception:
        pass
    hint.pack(side=tk.LEFT)
    _make("Button", bar, text=_L('Open the full help'), command=open_help).pack(
        side=tk.LEFT, padx=(12, 0))


# 1.1.12 (choix de l'auteur) : toutes les cases « afficher ou pas » des bandeaux de l'overlay,
# au meme endroit, en mode Simple comme en Avance (memes variables)
_BANNERS = (
    ("o_state", _L('System (name, star, status)')), ("o_around", _L('To discover: unknowns ★')),
    ("o_planets", _L('Planets of the system')), ("o_bubble", _L('To discover: ○ and ◐')),
    ("o_bio", _L('System bio')), ("o_route", _L('Route')),
    ("o_scans", _L('Planet scan values')), ("poi", _L('Worth a look (points of interest)')),
    ("o_fuel", _L('Fuel alert')), ("radar", _L('Surface mini radar')),
    ("o_toast", _L('Action messages')), ("o_banner", _L('“UNDISCOVERED” banner on arrival')),
)


def _banners_block(t: _Tab, parent: str | None = None) -> None:
    """Grille de cases sur deux colonnes : un bandeau par case."""
    box = _make("Frame", t.frame)
    box.grid(row=t.row, column=0, columnspan=4, sticky=tk.W, padx=(t.pad(), 0))
    t.row += 1
    widgets = []
    for i, (key, text) in enumerate(_BANNERS):
        if key not in _vars:
            continue
        cb = _make("Checkbutton", box, text=text, variable=_vars[key], anchor=tk.W, width=34)
        cb.grid(row=i // 2, column=i % 2, sticky=tk.W, padx=(0, 12))
        widgets.append(cb)
        t.names.append(key)
    t._depend(widgets, parent)


def _radio_row(t: _Tab, label: str, name: str, choices, parent: str | None = None) -> None:
    lab = _make("Label", t.frame, text=label)
    lab.grid(row=t.row, column=0, sticky=tk.W, padx=(t.pad(), 12))
    box = _make("Frame", t.frame)
    box.grid(row=t.row, column=1, columnspan=3, sticky=tk.W)
    widgets = [lab]
    for value, text in choices:
        rb = _make("Radiobutton", box, text=text, variable=_vars[name], value=value)
        rb.pack(side=tk.LEFT, padx=(0, 12))
        widgets.append(rb)
    t._depend(widgets, parent)
    t.row += 1


def _scale_row(t: _Tab, label: str, name: str, lo: int, hi: int, unit: str,
               parent: str | None = None) -> None:
    lab = _make("Label", t.frame, text=label)
    lab.grid(row=t.row, column=0, sticky=tk.W, padx=(t.pad(), 12))
    box = _make("Frame", t.frame)
    box.grid(row=t.row, column=1, columnspan=3, sticky=tk.W)
    sc = _make("Scale", box, variable=_vars[name], from_=lo, to=hi, orient=tk.HORIZONTAL,
               length=180, resolution=10, showvalue=False)
    sc.pack(side=tk.LEFT)
    _make("Label", box, textvariable=_vars[name]).pack(side=tk.LEFT, padx=(8, 0))
    _make("Label", box, text=unit).pack(side=tk.LEFT, padx=(2, 0))
    t._depend([lab, sc], parent)
    t.row += 1


def plugin_prefs(parent: nb.Notebook, cmdr: str, is_beta: bool) -> tk.Frame:
    try:
        return _build_prefs(parent)
    except Exception as ex:
        logger.error("plugin_prefs failed", exc_info=ex)
        frame = _make("Frame", parent)
        _make(
            "Label", frame, justify=tk.LEFT,
            text=(
                _L('FirstFinder: the settings page could not be built.\n{v1}: {ex}\nSend this message (and the EDMC log) to get it fixed.').format(v1=type(ex).__name__, ex=ex)
            ),
        ).grid(row=0, column=0, sticky=tk.W)
        return frame


def prefs_changed(cmdr: str, is_beta: bool) -> None:
    def sources() -> tuple[int, ...]:
        return tuple(_setting_int(k, 1) for k in (K_EDSM, K_SPANSH, K_OUT, K_EDASTRO))

    before = sources()
    scoop_before = _setting_int(K_ROUTE_SCOOPONLY, 0)
    try:
        # 0.73.3 : disposition par vaisseau -> ce qu'on regle (position, mode, taille) est
        # enregistre pour le vaisseau actuel, sinon l'overlay garderait l'ancienne disposition
        if _vars["shipprof"].get() and S.ship_type:
            lim = {k: (lo, hi) for k, _n, lo, hi in _INT_SETTINGS}
            S.layouts[S.ship_type] = {
                short: max(lim[key][0], min(lim[key][1], int(_vars[INT_NAMES[key]].get())))
                for key, short in LAYOUT_KEYS.items()
            }
            _save_layouts()
            S.native_dirty = True
    except (tk.TclError, ValueError, KeyError) as ex:
        logger.debug("Disposition du vaisseau non enregistree", exc_info=ex)
    for key, name, low, high in _INT_SETTINGS:
        try:
            config.set(key, max(low, min(high, int(_vars[name].get()))))
        except (tk.TclError, ValueError, KeyError) as ex:
            logger.debug(f"Reglage ignore : {name}", exc_info=ex)
    try:
        config.set(K_ST_OFF, " ".join(c for c in STAR_CLASSES if not _star_vars[c].get()))
    except (tk.TclError, KeyError) as ex:
        logger.debug("Filtre d'etoiles ignore", exc_info=ex)
    for key, parser in (
        (K_NEXTKEY, _parse_combo), (K_DEADKEY, _parse_combo), (K_REPEATKEY, _parse_combo),
        (K_KILLKEY, _parse_combo), (K_MODCOPY, _parse_mods), (K_MODBOXEL, _parse_mods),
        (K_MODROUTE, _parse_mods),
    ):
        try:
            value = _svars[key].get().strip()
        except (tk.TclError, KeyError):
            continue
        if parser(value) is not None:
            config.set(key, value)
        else:
            logger.warning(f"Combinaison invalide ignoree : {value!r}")
    for key in (K_KEY_SCAN, K_KEY_OVL, K_KEY_ANALYSIS, K_KEY_EXPLORE, K_KEY_TARGET, K_KEY_HERE, K_KEY_DEST):
        try:
            value = _svars[key].get().strip()
        except (tk.TclError, KeyError):
            continue
        if not value or _parse_combo(value) is not None:
            config.set(key, value)
        else:
            logger.warning(f"Combinaison invalide ignoree : {value!r}")
    try:
        honk_value = _svars[K_HONKKEY].get().strip()
        if not honk_value or _parse_combo(honk_value, allow_bare=True) is not None:
            config.set(K_HONKKEY, honk_value)
        else:
            logger.warning(f"Touche du detecteur invalide ignoree : {honk_value!r}")
    except (tk.TclError, KeyError) as ex:
        logger.debug("Touche du detecteur ignoree", exc_info=ex)
    try:
        theme_name = _theme_key(_svars[K_THEME].get())
        if theme_name in THEMES:
            config.set(K_THEME, theme_name)
        home = _svars[K_HOME].get().strip()
        config.set(K_HOME, home or "Sol")
        fold = _svars[K_FOLD_KEYS].get().strip()
        config.set(K_FOLD_KEYS, fold if _parse_fold_keys(fold) else FOLD_KEYS_DEFAULT)
        for ckey in COLOR_KEYS:
            color = _svars[K_COLOR[ckey]].get().strip()
            config.set(K_COLOR[ckey], color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "")
    except (tk.TclError, KeyError) as ex:
        logger.debug("Theme ignore", exc_info=ex)
    try:
        from .fenetre import sync
        sync()  # cases et mode de la fenetre d'accord avec les reglages
    except Exception as ex:
        logger.debug("Fenetre non synchronisee", exc_info=ex)
    if sources() != before:
        # seules les sources modifiees justifient de reinterroger les serveurs
        with S.lock:
            S.cache.clear()
            names = list(S.cands) if _route_on() else []
        for name in names[:20]:
            _enqueue(name, force=True)
        _enqueue(S.current, force=True, bodies=True)
    if _setting_int(K_ROUTE_SCOOPONLY, 0) != scoop_before:
        # case « que des ravitaillables » changee : itineraire en cours recalcule tout de suite (auteur)
        try:
            from .itineraire import replot_current
            replot_current(_L('scoopable option changed'))
        except Exception as ex:
            logger.debug("Recalcul de l'itineraire impossible", exc_info=ex)
    S.proposed.clear()
    _start_hotkeys()
    _apply_route_option()
    _refresh_ui()
