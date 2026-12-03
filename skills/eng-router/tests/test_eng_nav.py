"""Тесты eng_nav на синтетической фикстуре: реальный контент меняется, тесты от него не зависят."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import eng_nav  # noqa: E402

FOCUS = """focus_tree = {
\tid = eng_tree
\tcountry = { factor = 0 modifier = { add = 10 tag = ENG } }

\t### Alpha Tree ###
\tfocus = {
\t\tid = ENG_alpha
\t\ticon = ENG_alpha_icon
\t\tx = 5
\t\ty = 0
\t\tcost = 5
\t\tcompletion_reward = {
\t\t\tcountry_event = { id = britain_alpha.1 days = 3 }
\t\t\tadd_ideas = ENG_shared_name
\t\t\tset_country_flag = ENG_alpha_done
\t\t}
\t}
\tfocus = {
\t\tid = ENG_beta
\t\tx = 1
\t\ty = 1
\t\trelative_position_id = ENG_alpha
\t\tprerequisite = { focus = ENG_alpha }
\t\tmutually_exclusive = { focus = ENG_gamma }
\t\tcompletion_reward = { activate_decision = ENG_alpha_decision }
\t}
\t### Beta Tree ###
\tfocus = {
\t\tid = ENG_gamma
\t\tx = -1
\t\ty = 1
\t\trelative_position_id = ENG_alpha
\t\tprerequisite = { focus = ENG_alpha focus = ENG_beta } # OR-группа
\t\tmutually_exclusive = { focus = ENG_beta }
\t}
\tfocus = {
\t\tid = ENG_shared_name
\t\tx = 0 y = 0
\t\tprerequisite = { focus = ENG_gamma }
\t}
\tfocus = {
\t\tid = ENG_cycle_a
\t\tx = 0 y = 0
\t\trelative_position_id = ENG_cycle_b
\t}
\tfocus = {
\t\tid = ENG_cycle_b
\t\tx = 0 y = 0
\t\trelative_position_id = ENG_cycle_a
\t}
\tfocus = {
\t\tid = ENG_delta
\t\tx = 3
\t\ty = 3
\t\trelative_position_id = ENG_alpha
\t\tprerequisite = { focus = ENG_epsilon }
\t\tmutually_exclusive = { focus = ENG_alpha }
\t\tbypass = { has_completed_focus = ENG_ghost_focus }
\t\tcompletion_reward = { country_event = { id = britain_alpha.99 } }
\t}
\tfocus = {
\t\tid = ENG_epsilon
\t\tx = 3
\t\ty = 3
\t\trelative_position_id = ENG_alpha
\t\tprerequisite = { focus = ENG_delta }
\t}
\tshortcut = { name = ENG_alpha_tree target = ENG_alpha }
}
"""

EVENTS = """add_namespace = britain_alpha

#Alpha Chain
country_event = {
\tid = britain_alpha.1
\ttitle = britain_alpha.1.t
\tdesc = britain_alpha.1.d
\tpicture = GFX_alpha
\tis_triggered_only = yes
\toption = {
\t\tname = britain_alpha.1.a
\t\tENG_do_effect = yes
\t}
}
#Second chain
news_event = {
\tid = britain_alpha.2
\ttitle = britain_alpha.2.t
\tis_triggered_only = yes
\toption = { name = britain_alpha.2.a }
}
#Lonely chain
country_event = {
\tid = britain_alpha.3
\ttitle = britain_alpha.3.t
\tis_triggered_only = yes
\toption = { name = britain_alpha.3.a }
}
#Hidden chain
country_event = {
\tid = britain_alpha.4
\ttitle = britain_alpha.4.t
\thidden = yes
\tis_triggered_only = yes
}
#Broken chain
country_event = {
\tid = britain_alpha.5
\ttitle = britain_alpha.5.t
\tpicture = GFX_missing_event_picture
\tis_triggered_only = yes
\toption = { name = britain_alpha.5.a }
}
"""

IDEAS = """ideas = {
\tcountry = {
\t\t### FIRST ###
\t\tENG_idea_one = {
\t\t\tpicture = alpha_pic
\t\t\tmodifiers = { stability_factor = 0.1 }
\t\t}
\t\tENG_shared_name = {
\t\t\tpicture = missing_pic
\t\t}
\t\tENG_pic_idea = {
\t\t\tpicture = nope_pic
\t\t}
\t}
\thidden_ideas = {
\t\tENG_hidden_one = { }
\t\t### SECOND ###
\t\tENG_hidden_two = { }
\t}
}
"""

DECISIONS = """ENG_cat = {
\tENG_alpha_decision = {
\t\ticon = x
\t\tcomplete_effect = { country_event = britain_alpha.2 }
\t}
}
"""

EFFECTS = "ENG_do_effect = {\n\tadd_stability = 0.01\n}\n"

LOC = (
    "l_english:\n"
    " #Alpha\n"
    ' ENG_alpha:0 "§tAlpha Focus§!"\n'
    ' ENG_alpha_desc:0 "Alpha description"\n'
    ' ENG_beta:0 "Beta Focus"\n'
    ' ENG_shared_name:0 "Shared Name"\n'
    ' ENG_idea_one:0 "Idea One"\n'
    " #Events\n"
    ' britain_alpha.1.t:0 "Alpha Event"\n'
    ' britain_alpha.1.d:0 "Alpha event text"\n'
    ' britain_alpha.1.a:0 "Fine"\n'
    ' britain_alpha.2.t:0 "Second Event"\n'
    ' ENG_orphan_tooltip:0 "Orphan Zeta tooltip"\n'
    ' ENG_tt:0 "[ENG_idea_one_loc] [ENG_missing_loc] [ENG_idea_one_text]"\n'
    ' ENG_idea_one_text:0 "Idea text key"\n'
    ' ENG_beta:0 "Beta Focus Again"\n'
)

SLOC = (
    "defined_text = {\n\tname = ENG_idea_one_loc\n\ttext = { localization_key = ENG_idea_one_text }\n}\n"
    "defined_text = {\n\tname = ENG_unused_loc\n\ttext = { localization_key = ENG_idea_one_text }\n}\n"
)

TAGS = 'ENG = "countries/United Kingdom.txt"\nNIR = "countries/Northern Ireland"\nGER = "countries/Germany"\n'

ON_ACTIONS = "on_actions = {\n\ton_startup = {\n\t\teffect = { country_event = britain_alpha.2 }\n\t}\n}\n"


def write(root: Path, rel: str, text: str, *, crlf: bool = False, bom: bool = False) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace("\n", "\r\n") if crlf else text
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data.encode("utf-8"))


def build_fixture(root: Path) -> None:
    md = "mdredux"
    write(root, f"{md}/common/national_focus/United Kingdom_Focus_Tree.txt", FOCUS, crlf=True, bom=True)
    write(root, f"{md}/events/Britain.txt", EVENTS, crlf=True, bom=True)
    write(root, f"{md}/common/ideas/Britain_ideas.txt", IDEAS)
    write(root, f"{md}/common/decisions/United Kingdom.txt", DECISIONS)
    write(root, f"{md}/common/scripted_effects/99_ENG_scripted_effects..txt", EFFECTS)
    write(root, f"{md}/common/on_actions/00_on_actions.txt", ON_ACTIONS)
    write(root, f"{md}/common/scripted_localisation/99_ENG_scripted_localisation.txt", SLOC)
    write(root, f"{md}/common/country_tags/00_countries.txt", TAGS)
    write(root, f"{md}/localisation/english/MD_focus_ENG_l_english.yml", LOC, crlf=True, bom=True)
    gfx = root / md / "interface" / "legacy.gfx"
    gfx.parent.mkdir(parents=True, exist_ok=True)
    gfx.write_bytes(b'spriteType = { name = "GFX_idea_alpha_pic" }\n# \xf1 not utf-8\n')


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        build_fixture(self.root)
        eng_nav._LINES_CACHE.clear()
        self.ix = eng_nav.Index(self.root)

    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = eng_nav.main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()


class ScannerTests(unittest.TestCase):
    def test_comments_and_strings_do_not_affect_braces(self) -> None:
        lines = ['a = {', '\tb = "text with } and # inside" # comment { }', '\tc = { d = 1 }', '}']
        blocks, unbalanced = eng_nav.scan(lines)
        self.assertEqual(unbalanced, 0)
        self.assertEqual([(b.key, b.start, b.end, b.depth) for b in blocks], [("a", 1, 4, 0), ("c", 3, 3, 1)])

    def test_unbalanced_braces_are_counted(self) -> None:
        self.assertEqual(eng_nav.scan(["a = {", "\tb = {", "\t}"])[1], 1)  # не закрыт внешний блок
        self.assertEqual(eng_nav.scan(["}", "a = { }"])[1], 1)  # лишняя закрывающая

    def test_block_after_equals_on_next_line_keeps_key(self) -> None:
        blocks, unbalanced = eng_nav.scan(["name =", "{", "}"])
        self.assertEqual((blocks[0].key, blocks[0].start, blocks[0].end, unbalanced), ("name", 2, 3, 0))

    def test_scalars_captured_for_direct_parent_only(self) -> None:
        blocks, _ = eng_nav.scan(["focus = {", "\tid = A", "\treward = { id = INNER }", "}"])
        self.assertEqual(blocks[0].sc, {"id": "A"})
        self.assertEqual(blocks[1].sc, {"id": "INNER"})


class DefinitionTests(Base):
    def test_focus_defs_sections_prereq_excl(self) -> None:
        beta = self.ix.lookup("ENG_beta", "focus")[0]
        self.assertEqual(beta.section, "Alpha Tree")
        self.assertEqual(beta.extra["prereq"], [["ENG_alpha"]])
        self.assertEqual(beta.extra["excl"], ["ENG_gamma"])
        gamma = self.ix.lookup("ENG_gamma", "focus")[0]
        self.assertEqual(gamma.section, "Beta Tree")
        self.assertEqual(gamma.extra["prereq"], [["ENG_alpha", "ENG_beta"]])  # OR внутри одного блока
        self.assertEqual(self.ix.lookup("ENG_alpha_tree")[0].kind, "shortcut")

    def test_focus_positions_relative_chain_and_cycle(self) -> None:
        pos = eng_nav.focus_positions(self.ix)
        self.assertEqual(pos["ENG_alpha"], (5, 0))
        self.assertEqual(pos["ENG_beta"], (6, 1))
        self.assertEqual(pos["ENG_gamma"], (4, 1))
        self.assertIsNone(pos["ENG_cycle_a"])  # цикл не должен зависать
        self.assertIsNone(pos["ENG_cycle_b"])

    def test_events_have_chain_comment_and_kind(self) -> None:
        e1, e2 = self.ix.lookup("britain_alpha.1")[0], self.ix.lookup("britain_alpha.2")[0]
        self.assertEqual((e1.section, e1.group), ("Alpha Chain", "country_event"))
        self.assertEqual((e2.section, e2.group), ("Second chain", "news_event"))

    def test_hidden_idea_does_not_inherit_header_of_previous_group(self) -> None:
        self.assertEqual(self.ix.lookup("ENG_idea_one")[0].section, "country:FIRST")
        self.assertEqual(self.ix.lookup("ENG_hidden_one")[0].section, "hidden_ideas")
        self.assertEqual(self.ix.lookup("ENG_hidden_two")[0].section, "hidden_ideas:SECOND")

    def test_decision_nested_in_category(self) -> None:
        cat = self.ix.lookup("ENG_cat")[0]
        dec = self.ix.lookup("ENG_alpha_decision")[0]
        self.assertEqual((cat.kind, dec.kind, dec.group), ("category", "decision", "ENG_cat"))
        self.assertIs(self.ix.def_at(dec.path, dec.start + 1), dec)  # самое вложенное определение

    def test_missing_files_do_not_break_index(self) -> None:
        missing = [i for i in self.ix.files if not i.exists]
        self.assertTrue(missing)  # большинство файлов в фикстуре отсутствует — это штатно


class LocTests(Base):
    def test_loc_lines_text_and_bom(self) -> None:
        entry = self.ix.loc["ENG_alpha"][0]
        self.assertEqual((entry.line, entry.text), (3, "§tAlpha Focus§!"))
        self.assertEqual(eng_nav.strip_loc(entry.text), "Alpha Focus")

    def test_titles_resolve_for_each_kind(self) -> None:
        self.assertEqual(self.ix.title_of(self.ix.lookup("britain_alpha.1")[0]).text, "Alpha Event")
        self.assertEqual(self.ix.title_of(self.ix.lookup("ENG_idea_one")[0]).text, "Idea One")
        self.assertEqual(self.ix.desc_of(self.ix.lookup("ENG_alpha", "focus")[0]).text, "Alpha description")

    def test_non_utf8_gfx_is_tolerated(self) -> None:
        self.assertIn("GFX_idea_alpha_pic", self.ix.sprites)


class SearchTests(Base):
    def test_token_search_respects_word_boundaries(self) -> None:
        names = {(h.path, h.line) for h in eng_nav.search_token(self.root, "britain_alpha.1")}
        self.assertTrue(all(p != "common/on_actions/00_on_actions.txt" for p, _ in names))
        self.assertEqual(eng_nav.search_token(self.root, "ENG_alph"), [])  # префикс — не вхождение
        self.assertTrue(eng_nav.search_token(self.root, "ENG_alpha"))

    def test_incoming_separates_same_named_focus_and_idea(self) -> None:
        focus = self.ix.lookup("ENG_shared_name", "focus")[0]
        idea = self.ix.lookup("ENG_shared_name", "idea")[0]
        inc_focus, _ = eng_nav.incoming(self.ix, focus)
        inc_idea, _ = eng_nav.incoming(self.ix, idea)
        # `add_ideas = ENG_shared_name` в фокусе ENG_alpha — ссылка на идею, а не на одноимённый фокус
        self.assertEqual(inc_idea, {"focus": ["ENG_alpha"]})
        self.assertEqual(inc_focus, {})

    def test_incoming_reports_references_outside_eng_definitions(self) -> None:
        by_kind, outside = eng_nav.incoming(self.ix, self.ix.lookup("britain_alpha.2")[0])
        self.assertEqual(by_kind.get("decision"), ["ENG_alpha_decision"])
        self.assertEqual([(h.path, h.line) for h in outside], [("common/on_actions/00_on_actions.txt", 3)])

    def test_outgoing_uses_context_key(self) -> None:
        out = eng_nav.outgoing(self.ix, self.ix.lookup("ENG_alpha", "focus")[0])
        self.assertEqual(out.get("event"), ["britain_alpha.1"])
        self.assertEqual(out.get("idea"), ["ENG_shared_name"])  # не фокус с тем же именем


class LintTests(Base):
    def lint(self, only: str = "") -> tuple[int, str]:
        args = ["lint", "--limit", "50"] + (["--only", only] if only else [])
        code, out, _ = self.run_cli(*args)
        return code, out

    def test_focus_structure_findings(self) -> None:
        code, out = self.lint("focus")
        self.assertEqual(code, 1)
        self.assertIn("[focus-collision]", out)
        self.assertIn("одна клетка (8, 3): ENG_delta, ENG_epsilon", out)
        self.assertIn("[focus-prereq-cycle]", out)
        cycle = next(ln for ln in out.splitlines() if "цикл prerequisite" in ln)
        self.assertTrue("ENG_delta" in cycle and "ENG_epsilon" in cycle)
        self.assertIn("исключает ENG_alpha, но ENG_alpha не исключает его в ответ", out)
        self.assertIn("ENG_delta  United Kingdom_Focus_Tree.txt", out)
        self.assertIn("[focus-position]", out)  # цикл relative_position_id у ENG_cycle_a/b
        self.assertNotIn("исключает ENG_gamma, но", out)  # ENG_beta и ENG_gamma исключают друг друга

    def test_event_findings_respect_hidden_events(self) -> None:
        _, out = self.lint("events")
        self.assertIn("britain_alpha.3  Britain.txt", out)
        self.assertIn("britain_alpha.5  Britain.txt", out)
        self.assertNotIn("britain_alpha.1  Britain.txt:4-14  никто", out)  # событие вызывает фокус
        self.assertIn("title = britain_alpha.5.t: нет в локализации", out)
        self.assertIn("опция britain_alpha.5.a: нет в локализации", out)
        no_loc = [ln for ln in out.splitlines() if "нет в локализации" in ln]
        self.assertFalse(any("britain_alpha.4" in ln for ln in no_loc))  # скрытому событию loc не нужна

    def test_dangling_refs_found_by_context_only(self) -> None:
        _, out = self.lint("refs")
        self.assertIn("has_completed_focus = ENG_ghost_focus: focus с таким ID нигде не определён", out)
        self.assertIn("country_event = britain_alpha.99: event с таким ID нигде не определён", out)
        dangling = out.split("[dangling-ref]", 1)[1].split("\n[", 1)[0].strip().splitlines()[1:]
        self.assertEqual(len(dangling), 2)  # существующие ENG_alpha, britain_alpha.1 и др. ссылками-призраками не считаются

    def test_scripted_loc_findings(self) -> None:
        _, out = self.lint("sloc")
        self.assertIn("[sloc-undefined]", out)
        self.assertIn("ENG_missing_loc", out)
        self.assertIn("[sloc-key-as-call]", out)
        self.assertIn("ENG_idea_one_text", out)
        self.assertIn("[sloc-unused]", out)
        self.assertIn("ENG_unused_loc", out)
        unused = out.split("[sloc-unused]", 1)[1]
        self.assertNotIn("ENG_idea_one_loc", unused)  # он вызывается из ENG_tt

    def test_assets_tags_and_loc_findings(self) -> None:
        _, out = self.lint("assets,tags,loc")
        self.assertIn("ENG_pic_idea", out)
        self.assertIn("picture = nope_pic: нет GFX_idea_nope_pic", out)
        self.assertIn("picture = GFX_missing_event_picture: нет спрайта", out)
        self.assertNotIn("ENG_idea_one  ", out.split("[sprite-missing]", 1)[1])  # alpha_pic определён в legacy.gfx
        self.assertIn('[tag-path] 1', out)
        self.assertIn('NIR  00_countries.txt:2  путь "countries/Northern Ireland" без .txt', out)
        self.assertNotIn("GER", out)  # теги других стран не проверяются
        self.assertIn("ENG_beta  MD_focus_ENG_l_english.yml  ключ определён 2 раза с разным текстом", out)

    def test_unknown_group_is_an_input_error(self) -> None:
        code, _, err = self.run_cli("lint", "--only", "nope")
        self.assertEqual(code, 2)
        self.assertIn("доступны", err)

    def test_clean_group_returns_zero(self) -> None:
        for rel in ("common/country_tags/00_countries.txt",):
            write(self.root, f"mdredux/{rel}", 'ENG = "countries/United Kingdom.txt"\n')
        code, out = self.lint("tags")
        self.assertEqual((code, "находок нет" in out), (0, True))


class CommandTests(Base):
    def test_find_ranks_name_before_title_and_filters_options(self) -> None:
        code, out, _ = self.run_cli("find", "alpha")
        self.assertEqual(code, 0)
        self.assertLess(out.index("ENG_alpha "), out.index("britain_alpha.1 "))
        self.assertNotIn("britain_alpha.1.a", out)  # ключ опции покрыт событием

    def test_find_reports_loc_only_keys_and_empty_exit_code(self) -> None:
        code, out, _ = self.run_cli("find", "zeta")
        self.assertEqual(code, 0)
        self.assertIn("ENG_orphan_tooltip", out)
        code, _, err = self.run_cli("find", "nonexistentword")
        self.assertEqual(code, 1)
        self.assertIn("ничего не найдено", err)

    def test_show_prints_block_and_loc(self) -> None:
        code, out, _ = self.run_cli("show", "britain_alpha.1")
        self.assertEqual(code, 0)
        self.assertIn("== event britain_alpha.1  events/Britain.txt:4-14", out)
        self.assertIn("is_triggered_only = yes", out)
        self.assertNotIn("\r", out)
        self.assertIn('britain_alpha.1.t: "Alpha Event"', out)
        self.assertIn('britain_alpha.1.a: "Fine"', out)

    def test_show_unknown_id_suggests_similar(self) -> None:
        code, _, err = self.run_cli("show", "ENG_alph")
        self.assertEqual(code, 1)
        self.assertIn("ENG_alpha", err)

    def test_ctx_for_focus_lists_links(self) -> None:
        code, out, _ = self.run_cli("ctx", "ENG_alpha", "-k", "focus")
        self.assertEqual(code, 0)
        self.assertIn("abs(5,0)", out)
        self.assertIn("-> children: ENG_beta, ENG_gamma", out)
        self.assertIn("fires/uses events: britain_alpha.1@", out)
        self.assertIn("flags: set ENG_alpha_done", out)

    def test_ctx_event_without_callers_is_flagged(self) -> None:
        _, out, _ = self.run_cli("ctx", "britain_alpha.3")
        self.assertIn("никто не вызывает", out)
        _, out, _ = self.run_cli("ctx", "britain_alpha.1")
        self.assertIn("opt britain_alpha.1.a: Fine", out)
        self.assertIn("used-by focus: ENG_alpha@", out)

    def test_refs_marks_definition_line(self) -> None:
        code, out, _ = self.run_cli("refs", "britain_alpha.2")
        self.assertEqual(code, 0)
        self.assertIn("events/Britain.txt: 17*", out)
        self.assertIn("common/on_actions/00_on_actions.txt: 3", out)

    def test_branch_dossier_collects_events_ideas_decisions_and_loc(self) -> None:
        code, out, _ = self.run_cli("branch", "alpha")
        self.assertEqual(code, 0)
        self.assertIn("ветка «Alpha Tree»", out)
        self.assertIn("events britain_alpha ×1 (всего в namespace 5", out)
        self.assertIn("country:FIRST ×1", out)  # идея ENG_shared_name лежит в группе country под заголовком FIRST
        self.assertIn("decision: ENG_alpha_decision", out)
        self.assertIn("loc (MD_focus_ENG_l_english.yml): focus 3-5(3) | ideas 6 | events 9-11(3)", out)
        self.assertEqual(self.run_cli("branch", "nosuchbranch")[0], 1)

    def test_hooks_lists_external_references_only(self) -> None:
        code, out, _ = self.run_cli("hooks", "--names")
        self.assertEqual(code, 0)
        self.assertIn("common/on_actions/00_on_actions.txt", out)
        self.assertIn("britain_alpha.2@3", out)
        self.assertNotIn("Britain.txt", out)  # собственные файлы ENG не считаются «внешними»

    def test_loc_glob_and_exact(self) -> None:
        code, out, _ = self.run_cli("loc", "britain_alpha.1.*")
        self.assertEqual(code, 0)
        self.assertEqual(len([ln for ln in out.splitlines() if ln.startswith("britain_alpha.1.")]), 3)
        self.assertEqual(self.run_cli("loc", "NOPE_KEY")[0], 1)

    def test_ls_sections(self) -> None:
        _, out, _ = self.run_cli("ls", "focus")
        self.assertIn("Alpha Tree", out)
        self.assertIn("shortcut ENG_alpha_tree -> ENG_alpha", out)
        _, out, _ = self.run_cli("ls", "focus", "beta")
        self.assertIn("## Beta Tree", out)
        self.assertIn("ENG_gamma", out)
        self.assertNotIn("## Alpha Tree", out)
        _, out, _ = self.run_cli("ls", "events")
        self.assertIn("britain_alpha", out)
        _, out, _ = self.run_cli("ls", "ideas")
        self.assertIn("hidden_ideas:SECOND", out)

    def test_map_reports_missing_files(self) -> None:
        code, out, _ = self.run_cli("map")
        self.assertEqual(code, 0)
        self.assertIn("ОТСУТСТВУЕТ", out)
        self.assertIn("United Kingdom_Focus_Tree.txt", out)

    def test_exit_codes_for_bad_input(self) -> None:
        self.assertEqual(self.run_cli("ls", "nope")[0], 2)
        with tempfile.TemporaryDirectory() as empty:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(eng_nav.main(["--root", empty, "map"]), 2)


if __name__ == "__main__":
    unittest.main()
