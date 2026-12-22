import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parents[1] / "scripts" / "cubrid-tc-rules-check"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "tc-rules"
TC_DIR = "sql/_36_guava/cbrd_99999"

GOOD_SQL = """/**
 *  This test case verifies CBRD-99999: a demo of the header block
 *
 *  Coverage:
 *    Case 1:  an insert stores a row
 *    Case 2:  a bad cast fails with an error
 */

drop table if exists t_demo;
create table t_demo (a int);

evaluate 'Case 1: an insert stores a row; result = 1 row';
insert into t_demo values (1);
select a from t_demo order by a;

evaluate 'Case 2: a bad cast fails with an error';
select cast('x' as int) from db_root;

drop table t_demo;
"""

GOOD_ANSWER = """===================================================
0
===================================================

Case 1: an insert stores a row; result = 1 row

===================================================
1
===================================================
a
1

===================================================

Case 2: a bad cast fails with an error

===================================================
Error:-181
===================================================
0
"""


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


class TcRulesCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "tc"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "develop")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        self.write("sql/rules/writing-rules.md", "# sql writing rules\n")
        self.write("sql/_01_object/cases/old.sql", "select 1 from db_root;\n")
        self.write("sql/_01_object/answers/old.answer", "1\n")
        self.commit("base")
        git(self.repo, "switch", "-q", "-c", "tc/pr-1")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text, mode="w"):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text)

    def commit(self, message):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", message)

    def add_tc(self, name="cbrd_99999", sql=GOOD_SQL, answer=GOOD_ANSWER, message="Add testcase for demo"):
        self.write(f"{TC_DIR}/cases/{name}.sql", sql)
        if answer is not None:
            self.write(f"{TC_DIR}/answers/{name}.answer", answer)
        self.commit(message)

    def run_check(self, *extra, branch="tc/pr-1"):
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", branch, "--base", "develop",
             "--json", *extra],
            capture_output=True, text=True,
        )
        data = json.loads(proc.stdout)
        return proc.returncode, data

    def codes(self, data, severity="error"):
        return sorted({f["code"] for f in data["findings"] if f["severity"] == severity})

    # --- whole-branch results -----------------------------------------------------------------------------

    def test_good_tc_passes(self):
        self.add_tc()
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["result"], "PASS")
        self.assertEqual(self.codes(data), [])
        self.assertEqual(data["counts"]["checked_files"], 1)
        # the stub rulebook differs from the synced one
        self.assertIn("rulebook-changed", self.codes(data, "warning"))

    def test_strict_fails_on_warning(self):
        self.add_tc()
        rc, data = self.run_check("--strict")
        self.assertEqual(rc, 1)
        self.assertEqual(data["result"], "FAIL")

    def test_fixture_1060_passes(self):
        sql = (FIXTURES / "pass" / "1060.sql").read_text()
        answer = (FIXTURES / "pass" / "1060.answer").read_text()
        self.add_tc("cbrd_99999", sql, answer)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_fixture_cbrd_28051_prefix_fails(self):
        for sql in sorted((FIXTURES / "fail").glob("*.sql")):
            self.write(f"sql/_36_guava/cbrd_28051/cases/{sql.name}", sql.read_text())
            answer = sql.with_suffix(".answer")
            self.write(f"sql/_36_guava/cbrd_28051/answers/{answer.name}", answer.read_text())
        self.commit("[CBRD-28051] Add TCs for the DDL-time fixed-part row size check")
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        errors = {(Path(f["path"]).name, f["code"]) for f in data["findings"] if f["severity"] == "error"}
        self.assertIn(("cbrd_28051_fixed_part_ddl.sql", "coverage-empty"), errors)
        self.assertIn(("cbrd_28051_fixed_part_ddl.sql", "label-missing"), errors)
        self.assertIn(("cbrd_28051_force_inline_add_column.sql", "label-missing"), errors)
        self.assertIn(("cbrd_28051_self_ref_drop_super.sql", "coverage-missing"), errors)
        self.assertIn("commit-subject", self.codes(data, "warning"))
        self.assertIn("comment-expected-value", self.codes(data, "warning"))

    def test_text_output_and_exit_codes(self):
        self.add_tc(sql=GOOD_SQL.replace("evaluate 'Case 2: a bad cast fails with an error';\n", ""))
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-1", "--base", "develop"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("rule=sql/rules/writing-rules.md#header-and-labels label-coverage-mismatch", proc.stdout)
        self.assertIn("FAIL:", proc.stdout)

    def test_missing_branch_is_usage_error(self):
        rc, data = self.run_check(branch="tc/pr-404")
        self.assertEqual(rc, 2)
        self.assertEqual(data["result"], "ERROR")

    def test_pr_checks_origin_ref(self):
        self.add_tc()
        git(self.repo, "update-ref", "refs/remotes/origin/tc/pr-7", "tc/pr-1")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--pr", "7", "--base", "develop", "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["branch"], "origin/tc/pr-7")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--pr", "1", "--base", "develop", "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2, "a local tc/pr-1 alone is not what GitHub holds")

    def test_fetch_updates_remote_tracking_ref(self):
        origin = self.repo
        clone = Path(self.tmp.name) / "clone"
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
        git(origin, "switch", "-q", "tc/pr-1")
        self.add_tc(sql=GOOD_SQL.replace("evaluate 'Case 1", "evaluate 'case 1"))
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(clone), "--pr", "1", "--base", "origin/develop", "--fetch",
             "--json"],
            capture_output=True, text=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("label-format", self.codes(data))

    # --- scope -------------------------------------------------------------------------------------------

    def test_answer_only_change_is_out_of_scope(self):
        self.write("sql/_01_object/answers/old.answer", "2\n")
        self.commit("Revise testcase for old: new answer")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["counts"]["checked_files"], 0)

    def test_modified_old_tc_is_checked_and_waivable(self):
        self.write("sql/_01_object/cases/old.sql", "select 2 from db_root;\n")
        self.write("sql/_01_object/answers/old.answer", "2\n")
        self.commit("Revise testcase for old: select 2")
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        self.assertIn("header-missing", self.codes(data))
        rc, data = self.run_check("--waive", "sql/_01_object/cases/old.sql:one-line fix of a legacy TC")
        self.assertEqual(rc, 0, data["findings"])
        self.assertTrue(any(f["severity"] == "waived" for f in data["findings"]))

    def test_other_suites_print_skipped(self):
        self.write("medium/_01_demo/cases/demo.sql", "select 1;\n")
        self.commit("Add medium")
        rc, data = self.run_check()
        self.assertEqual(rc, 0)
        self.assertEqual(data["counts"]["skipped_files"], 1)
        self.assertEqual(data["counts"]["checked_files"], 0)
        self.assertEqual(data["result"], "SKIPPED")
        self.assertIn("suite-unsupported", self.codes(data, "warning"))
        rc_strict, data_strict = self.run_check("--strict")
        self.assertEqual(rc_strict, 1)
        self.assertEqual(data_strict["result"], "FAIL")

    def test_merge_of_base_is_not_in_scope(self):
        self.add_tc()
        git(self.repo, "switch", "-q", "develop")
        self.write("sql/_02_other/cases/bad.sql", "select 1 from db_root\n")
        self.write("sql/_02_other/answers/bad.answer", "1\n")
        self.commit("develop change")
        git(self.repo, "switch", "-q", "tc/pr-1")
        git(self.repo, "merge", "-q", "--no-edit", "develop")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["counts"]["checked_files"], 1)

    def test_stray_file_in_cases(self):
        self.write(f"{TC_DIR}/cases/cbrd_99999.sql.bk", "x\n")
        self.add_tc()
        rc, data = self.run_check()
        self.assertIn("stray-file", self.codes(data))

    # --- file checks -------------------------------------------------------------------------------------

    def assert_error(self, code, sql=GOOD_SQL, answer=GOOD_ANSWER, name="cbrd_99999"):
        self.add_tc(name, sql, answer)
        rc, data = self.run_check()
        self.assertEqual(rc, 1, data["findings"])
        self.assertIn(code, self.codes(data))
        return data

    def test_answer_missing_and_empty(self):
        self.assert_error("answer-missing", answer=None)

    def test_answer_empty(self):
        self.assert_error("answer-empty", answer="\n")

    def test_label_not_regenerated_in_answer(self):
        data = self.assert_error("answer-label-missing", answer=GOOD_ANSWER.replace("; result = 1 row", ""))
        self.assertIn("answer-label-stale", self.codes(data))

    def test_bom_and_cr(self):
        data = self.assert_error("encoding-bom", sql=b"\xef\xbb\xbf" + GOOD_SQL.replace("\n", "\r\n").encode())
        self.assertIn("encoding-cr", self.codes(data))

    def test_header_dashes_quote_question_semicolon(self):
        sql = GOOD_SQL.replace(" *  Coverage:", " *  -- a note\n *  don't ask why?\n *  drops t_demo;\n *\n *  Coverage:")
        data = self.assert_error("header-dashes", sql=sql)
        for code in ("block-comment-quote", "block-comment-question", "block-comment-semicolon"):
            self.assertIn(code, self.codes(data))

    def test_coverage_numbering_and_range(self):
        sql = GOOD_SQL.replace("Case 2:  a bad cast", "Case 3:  a bad cast")
        data = self.assert_error("coverage-numbering", sql=sql)
        self.assertIn("label-coverage-mismatch", self.codes(data))

    def test_coverage_range(self):
        sql = GOOD_SQL.replace("Case 2:  a bad cast fails with an error", "Case 2-3:  a bad cast fails")
        self.assert_error("coverage-range", sql=sql)

    def test_numbered_coverage_items(self):
        sql = GOOD_SQL.replace("Case 1:  an insert", "1 - an insert").replace("Case 2:  a bad", "2 - a bad")
        data = self.assert_error("coverage-empty", sql=sql)
        self.assertTrue(any("instead" in f["message"] for f in data["findings"]))

    def test_label_numbering_and_format(self):
        sql = GOOD_SQL.replace("evaluate 'Case 2: a bad cast fails with an error';", "evaluate 'Case B';")
        data = self.assert_error("label-format", sql=sql)
        self.assertIn("label-coverage-mismatch", self.codes(data))

    def test_label_non_ascii(self):
        sql = GOOD_SQL.replace("a bad cast fails with an error';", "a bad cast — fails';")
        self.assert_error("label-non-ascii", sql=sql, answer=GOOD_ANSWER.replace(
            "a bad cast fails with an error", "a bad cast — fails"))

    def test_comment_after_semicolon_and_last_statement(self):
        sql = GOOD_SQL.replace("insert into t_demo values (1);", "insert into t_demo values (1); -- one row")
        sql = sql.replace("drop table t_demo;\n", "drop table t_demo\n")
        data = self.assert_error("comment-after-semicolon", sql=sql)
        self.assertIn("last-statement-semicolon", self.codes(data))

    def test_control_lines(self):
        sql = GOOD_SQL.replace("drop table if exists t_demo;",
                               "-- holdcas on\n--+ server-message on\n--@queryPlan\ndrop table if exists t_demo;")
        data = self.assert_error("control-line-form", sql=sql)
        self.assertIn("control-left-on", self.codes(data))
        self.assertIn("plan-directive-form", self.codes(data))

    def test_control_words_in_comment(self):
        sql = GOOD_SQL.replace(" *  Coverage:", " *  keep the CAS with holdcas on\n *\n *  Coverage:")
        self.assert_error("control-words", sql=sql)

    def test_bind_line(self):
        sql = GOOD_SQL.replace("select a from t_demo order by a;", "$int, $1, $int\nselect a from t_demo where a = ?;")
        self.assert_error("bind-line-form", sql=sql)

    def test_plcsql_semicolon_comment_is_warning(self):
        sql = GOOD_SQL.replace("drop table t_demo;", """create or replace procedure p_demo as
begin
    x := 1; -- inside the body
    if x = 1 then
        null;
    end if;
end;
drop procedure p_demo;
drop table t_demo;""")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertIn("comment-after-semicolon", self.codes(data, "warning"))

    def test_backslash_escape_labels(self):
        sql = GOOD_SQL.replace("drop table if exists t_demo;",
                               "set system parameters 'no_backslash_escapes=no';\ndrop table if exists t_demo;")
        sql = sql.replace("an insert stores a row; result = 1 row'", "an insert of (\\') stores a row; result = 1 row'")
        answer = GOOD_ANSWER.replace("an insert stores a row; result = 1 row", "an insert of (') stores a row; result = 1 row")
        self.add_tc(sql=sql, answer=answer)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_known_wrong_result_line_is_not_a_case(self):
        sql = GOOD_SQL.replace(" *    Case 2:  a bad cast fails with an error",
                               " *    Case 2:  a bad cast fails with an error\n *    Case 2: known wrong result, CBRD-11111 (open)")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_warnings_for_path_and_expected_comment(self):
        self.write("sql/misc/cases/cbrd_99999_1.sql", GOOD_SQL.replace("select a from", "-- expect 1 row\nselect a from"))
        self.write("sql/misc/answers/cbrd_99999_1.answer", GOOD_ANSWER)
        self.commit("Add testcase for demo")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        warnings = self.codes(data, "warning")
        for code in ("path-placement", "path-split-name", "comment-expected-value"):
            self.assertIn(code, warnings)


    # --- review findings ---------------------------------------------------------------------------------

    def test_collation_answer_variant_is_allowed(self):
        self.write(f"{TC_DIR}/answers/cbrd_99999.answer_D_utf8_C_utf8_bin", GOOD_ANSWER)
        self.add_tc()
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_backslash_mode_starts_at_its_set_line(self):
        sql = GOOD_SQL.replace("select a from t_demo order by a;",
                               "select a from t_demo where 'x' like 'x' escape '\\';")
        sql = sql.replace("evaluate 'Case 2:", "set system parameters 'no_backslash_escapes=no';\nevaluate 'Case 2:")
        sql = sql.replace("drop table t_demo;", "set system parameters 'no_backslash_escapes=default';\ndrop table t_demo;")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_repeated_label_number_is_allowed(self):
        sql = GOOD_SQL.replace("select a from t_demo order by a;",
                               "select a from t_demo order by a;\nevaluate 'Case 1: the same row read again';\nselect a from t_demo;")
        answer = GOOD_ANSWER.replace("a\n1\n", "a\n1\n\n===================================================\n\nCase 1: the same row read again\n", 1)
        self.add_tc(sql=sql, answer=answer)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_one_line_procedure_closes_its_region(self):
        sql = GOOD_SQL.replace("drop table t_demo;", "create or replace procedure p_one() as begin null; end;\n"
                               "select 1 from db_root; -- note\ndrop procedure p_one;\ndrop table t_demo;")
        self.assert_error("comment-after-semicolon", sql=sql)

    def test_nested_block_end_keeps_region_open(self):
        sql = GOOD_SQL.replace("drop table t_demo;", """create or replace procedure p_nest as
begin
    begin
        null;
    end;
    null; -- after the inner block
end;
drop procedure p_nest;
drop table t_demo;""")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_trigger_body_on_one_line_is_not_two_statements(self):
        sql = GOOD_SQL.replace("drop table t_demo;", "create trigger tr_demo after update on t_demo execute begin null; end;\n"
                               "drop trigger tr_demo;\ndrop table t_demo;")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_trigger_without_begin_ends_at_semicolon(self):
        sql = GOOD_SQL.replace("drop table t_demo;", "create trigger tr_demo after update on t_demo execute update t_demo set a = 1;\n"
                               "select 1 from db_root; -- note\ndrop trigger tr_demo;\ndrop table t_demo;")
        self.assert_error("comment-after-semicolon", sql=sql)

    def test_control_words_across_line_end(self):
        sql = GOOD_SQL.replace("select cast('x' as int) from db_root;", "select cast('holdcas\non' as int) from db_root;")
        self.assert_error("control-words", sql=sql)

    def test_plain_comment_naming_control_words_is_fine(self):
        sql = GOOD_SQL.replace("drop table if exists t_demo;", "-- holdcas on keeps the CAS alive in other TCs\ndrop table if exists t_demo;")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_two_statements_on_one_line(self):
        sql = GOOD_SQL.replace("drop table t_demo;", "select 1 from db_root; drop table t_demo;")
        self.assert_error("statements-same-line", sql=sql)

    def test_changed_sql_without_answer_warns(self):
        self.add_tc()
        git(self.repo, "switch", "-q", "develop")
        git(self.repo, "merge", "-q", "--ff-only", "tc/pr-1")
        git(self.repo, "switch", "-q", "tc/pr-1")
        self.write(f"{TC_DIR}/cases/cbrd_99999.sql", GOOD_SQL.replace("create table", "-- a premise\ncreate table"))
        self.commit("Revise testcase for cbrd_99999: add a premise")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertIn("answer-not-changed", self.codes(data, "warning"))

    def test_session_variables_require_drop_variable(self):
        good = GOOD_SQL.replace(
            "drop table t_demo;",
            "set @x = 1;\nselect @y := 2, a into @a_out, @b_out from t_demo where a = @x;\n"
            "drop variable @x, @a_out, @b_out;\ndrop variable y;\ndrop table t_demo;",
        )
        self.add_tc(sql=good)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

        for bad_stmt in (
            "set @x = 1;",
            "select @y := 1 from db_root;",
            "select 1 into @z from db_root;",
            "set @re = 1;\ndrop variable @re;\nset @re = 2;",
        ):
            with self.subTest(bad_stmt=bad_stmt):
                self.tmp.cleanup()
                self.setUp()
                self.add_tc(sql=GOOD_SQL.replace("drop table t_demo;", f"{bad_stmt}\ndrop table t_demo;"))
                rc, data = self.run_check()
                self.assertEqual(rc, 1, data["findings"])
                self.assertIn("session-variable-undropped", self.codes(data))

    def test_commit_subject_accepts_six_rulebook_verbs_and_warns_legacy(self):
        for verb in ("Add", "Stabilize", "Revise", "Extend", "Refactor", "Fix"):
            with self.subTest(verb=verb):
                self.tmp.cleanup()
                self.setUp()
                self.add_tc(message=f"{verb} testcase for demo")
                rc, data = self.run_check()
                self.assertEqual(rc, 0, data["findings"])
                self.assertNotIn("commit-subject", self.codes(data, "warning"))

        self.tmp.cleanup()
        self.setUp()
        self.add_tc(message="Add sql testcase for legacy subject")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertIn("commit-subject", self.codes(data, "warning"))

    def test_non_ascii_path_is_checked(self):
        self.add_tc(name="cbrd_99999_caf\u00e9", sql=GOOD_SQL.replace("evaluate 'Case 1", "evaluate 'case 1"))
        rc, data = self.run_check()
        self.assertEqual(rc, 1, data["findings"])
        self.assertEqual(data["counts"]["checked_files"], 1)

    def test_label_with_trailing_space_matches_answer(self):
        sql = GOOD_SQL.replace("a bad cast fails with an error';", "a bad cast fails with an error ';")
        self.add_tc(sql=sql)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

    def test_waiver_of_sql_covers_its_answer(self):
        self.add_tc(answer=GOOD_ANSWER.replace("; result = 1 row", ""))
        rc, data = self.run_check("--waive", f"{TC_DIR}/cases/cbrd_99999.sql:approved by the user")
        self.assertEqual(rc, 0, data["findings"])
        self.assertNotIn("waiver-unused", self.codes(data, "warning"))

    # --- failure #86: shared-git-dir base resolution ----------------------------------------------------

    def _setup_disjoint_engine_origin(self):
        tc_develop = subprocess.run(
            ["git", "-C", str(self.repo), "rev-parse", "develop"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        git(self.repo, "checkout", "--orphan", "engine-develop")
        git(self.repo, "rm", "-rf", "--quiet", ".")
        self.write("src/engine.c", "int main(void) { return 0; }\n")
        self.commit("engine develop")
        engine_sha = subprocess.run(
            ["git", "-C", str(self.repo), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        git(self.repo, "update-ref", "refs/remotes/origin/develop", engine_sha)
        git(self.repo, "remote", "add", "origin", "https://github.com/CUBRID/cubrid.git")
        git(self.repo, "switch", "-q", "tc/pr-1")
        git(self.repo, "branch", "-D", "engine-develop")
        return tc_develop

    def test_shared_git_dir_resolves_base_from_tc_remote(self):
        self.add_tc()
        tc_develop = self._setup_disjoint_engine_origin()
        # Move local develop away so only tc/develop holds the TC base.
        git(self.repo, "branch", "-D", "develop")
        git(self.repo, "remote", "add", "tc", "https://github.com/CUBRID/cubrid-testcases.git")
        git(self.repo, "update-ref", "refs/remotes/tc/develop", tc_develop)
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-1", "--base", "origin/develop", "--json"],
            capture_output=True, text=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["result"], "PASS")
        self.assertEqual(data["base"], "tc/develop")

    def test_shared_git_dir_resolves_base_from_pr_url_via_gh(self):
        self.add_tc()
        tc_develop = self._setup_disjoint_engine_origin()
        git(self.repo, "branch", "-D", "develop")
        git(self.repo, "config", "branch.tc/pr-1.pr-url", "https://github.com/CUBRID/cubrid-testcases-private-ex/pull/5481")
        fake_bin = Path(self.tmp.name) / "bin"
        fake_bin.mkdir()
        gh = fake_bin / "gh"
        gh.write_text(f"""#!/usr/bin/env python3
import json, sys
print(json.dumps({{"baseRefName": "develop", "baseRefOid": "{tc_develop}"}}))
""")
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f"{fake_bin}:{os.environ['PATH']}")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-1", "--base", "origin/develop", "--json"],
            capture_output=True, text=True, env=env,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["result"], "PASS")
        self.assertIn("CUBRID/cubrid-testcases-private-ex#5481", data["base"])

    def test_disjoint_base_without_fallback_reports_origin_url(self):
        self.add_tc()
        self._setup_disjoint_engine_origin()
        git(self.repo, "branch", "-D", "develop")
        proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-1", "--base", "origin/develop", "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("https://github.com/CUBRID/cubrid.git", proc.stderr)

    # --- failure #83: shell TC checks -------------------------------------------------------------------

    GOOD_SHELL = """#!/bin/bash
:<<'DESCRIPTION'
Issue: CBRD-99999
Test: verify demo shell behavior.
DESCRIPTION
. $init_path/init.sh
init test

set -x
db=db_99999
rm -rf "$db"
mkdir -p "$db"
cd "$db"
cubrid_createdb -r "$db" --db-volume-size=20M --log-volume-size=20M
cd ..
cubrid server start "$db"
csql -u dba "$db" <<'EOF' > out.log 2>&1
select 1 from db_root;
EOF
if grep -q '1' out.log; then
  write_ok
else
  write_nok out.log
fi
cubrid server stop "$db"
cubrid deletedb "$db"
rm -rf "$db" out.log
finish
"""

    def add_shell_tc(self, path="shell/_40_guava/cbrd_99999/cases/cbrd_99999.sh", script=None, message="Add testcase for demo"):
        self.write(path, self.GOOD_SHELL if script is None else script)
        self.commit(message)

    def test_good_shell_tc_passes(self):
        git(self.repo, "switch", "-q", "develop")
        self.write("shell/rules/writing-rules.md", "# shell writing rules\n")
        self.commit("add shell rulebook")
        git(self.repo, "switch", "-q", "tc/pr-1")
        git(self.repo, "merge", "-q", "--no-edit", "develop")
        self.add_shell_tc()
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["result"], "PASS")
        self.assertEqual(data["counts"]["checked_files"], 1)
        self.assertEqual(data["rulebook"]["path"], "shell/rules/writing-rules.md")

    def test_shell_entry_name_mismatch_errors(self):
        self.add_shell_tc(path="shell/_40_guava/cbrd_99999/cases/wrong_name.sh")
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        self.assertIn("shell-entry-name", self.codes(data))

    def test_shell_shebang_and_description_rules(self):
        bad = self.GOOD_SHELL.replace("#!/bin/bash\n", "#!/bin/sh\n").replace("Issue: CBRD-99999\n", "")
        bad = bad.replace(":<<'DESCRIPTION'", ":<<DESCRIPTION")
        self.add_shell_tc(script=bad)
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        errors = self.codes(data)
        self.assertIn("shell-shebang", errors)
        self.assertIn("shell-heredoc-unquoted", errors)
        self.assertIn("shell-description-no-issue", errors)

    def test_shell_missing_init_verdict_and_finish(self):
        minimal = "#!/bin/bash\n:<<'DESCRIPTION'\nIssue: CBRD-99999\nDESCRIPTION\necho ok\n"
        self.add_shell_tc(script=minimal)
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        errors = self.codes(data)
        for code in ("shell-init-missing", "shell-verdict-missing", "shell-finish-missing"):
            self.assertIn(code, errors)

    def test_shell_forbidden_constructs(self):
        bad = self.GOOD_SHELL.replace(
            "set -x",
            "set \u2013x\nif [ \"$OS\" = \"Windows_NT\" ]; then echo win; fi\nmkdir -p /tmp/demo_dir\npkill cub\nwait_until 0.5 true\n",
        ).replace("write_nok out.log", "write_nok")
        bad += "exit 0\n"
        self.add_shell_tc(script=bad)
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        errors = self.codes(data)
        for code in (
            "shell-endash-set-x",
            "shell-windows-code",
            "shell-tmp-path",
            "shell-pkill",
            "shell-wait-until-fraction",
            "shell-write-nok-bare",
            "shell-exit-after-finish",
        ):
            self.assertIn(code, errors)

    def test_shell_warnings(self):
        warn_script = (
            self.GOOD_SHELL.replace("<<'EOF'", "<<EOF")
            .replace("--db-volume-size=20M --log-volume-size=20M", "")
            .replace("cubrid server start", "sleep 2\ncubrid server start")
            .replace('rm -rf "$db" out.log', 'ls /home/user/tmp\nrm -rf "$db" out.log')
        )
        self.add_shell_tc(script=warn_script, message="[CBRD-99999] add test")
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])
        warnings = self.codes(data, "warning")
        for code in (
            "shell-heredoc-unquoted",
            "shell-db-volume-size",
            "shell-sleep-no-comment",
            "shell-hardcoded-path",
            "commit-subject",
        ):
            self.assertIn(code, warnings)

    def test_shell_stray_result_artifact_and_win_answer(self):
        self.write("shell/_40_guava/cbrd_99999/cases/cbrd_99999.result", "cbrd_99999-1 : OK\n")
        self.write("shell/_40_guava/cbrd_99999/cases/cbrd_99999.answer_WIN", "1\n")
        self.add_shell_tc()
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        errors = self.codes(data)
        self.assertIn("shell-stray-artifact", errors)
        self.assertIn("shell-windows-code", errors)

    def test_shell_elf_binary_and_archive_detection(self):
        self.write("shell/_40_guava/cbrd_99999/cases/tool_bin", b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 16)
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            payload = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 8
            info = tarfile.TarInfo(name="pkg/helper_bin")
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
        self.write("shell/_40_guava/cbrd_99999/cases/pkg.tar.gz", buf.getvalue())
        self.add_shell_tc()
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        self.assertIn("shell-elf-binary", self.codes(data))
        self.assertIn("shell-elf-in-archive", self.codes(data, "warning"))

    def test_shell_cross_tc_cases_and_gdb_call_rules(self):
        common_ok = self.GOOD_SHELL.replace("set -x", "set -x\n. ../../common/ctp_run.sh")
        self.add_shell_tc(script=common_ok)
        rc, data = self.run_check()
        self.assertEqual(rc, 0, data["findings"])

        bad = (
            self.GOOD_SHELL.replace("set -x", "set -x\n. ../../_01_other/cases/common_func.sh\ngdb -batch -ex 'call foo()'")
            .replace(
                "finish\n",
                "gdb -p $pid <<'GDB_EOF'\ncall bar_func()\nquit\nGDB_EOF\nfinish\n",
            )
        )
        self.tmp.cleanup()
        self.setUp()
        self.add_shell_tc(script=bad)
        rc, data = self.run_check()
        self.assertEqual(rc, 1)
        self.assertIn("shell-other-tc-cases", self.codes(data))
        gdb_warnings = [f for f in data["findings"] if f["code"] == "shell-gdb-call"]
        self.assertEqual(len(gdb_warnings), 2, data["findings"])

    def test_shell_waiver_works(self):
        self.add_shell_tc(script=self.GOOD_SHELL.replace("#!/bin/bash\n", "#!/bin/sh\n"))
        rc, data = self.run_check("--waive", "shell/_40_guava/cbrd_99999/cases/cbrd_99999.sh:approved waiver")
        self.assertEqual(rc, 0, data["findings"])
        self.assertTrue(any(f["severity"] == "waived" for f in data["findings"]))

    # --- failure #84: review worktree branch resolution --------------------------------------------------

    def _rename_tc_branch_to_review(self):
        self.add_tc()
        git(self.repo, "branch", "-m", "tc/pr-1", "CBRD-27460-pr-5588")

    def test_review_worktree_resolves_branch_via_merge_config(self):
        self._rename_tc_branch_to_review()
        git(self.repo, "config", "branch.CBRD-27460-pr-5588.merge", "refs/heads/tc/pr-9054")
        rc, data = self.run_check(branch="tc/pr-9054")
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["result"], "PASS")
        self.assertIn("tc/pr-9054", data["branch"])

    def test_review_worktree_resolves_branch_via_pr_url_and_gh(self):
        self._rename_tc_branch_to_review()
        git(self.repo, "config", "branch.CBRD-27460-pr-5588.cubrid-role", "review")
        git(self.repo, "config", "branch.CBRD-27460-pr-5588.pr-url", "https://github.com/CUBRID/cubrid-testcases-private-ex/pull/5588")
        head_sha = subprocess.run(
            ["git", "-C", str(self.repo), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        fake_bin = Path(self.tmp.name) / "bin"
        fake_bin.mkdir()
        gh = fake_bin / "gh"
        gh.write_text(f"""#!/usr/bin/env python3
import json
print(json.dumps({{"headRefName": "tc/pr-9054", "headRefOid": "{head_sha}"}}))
""")
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f"{fake_bin}:{os.environ['PATH']}")
        ok_proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-9054", "--base", "develop", "--json"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)
        self.assertEqual(json.loads(ok_proc.stdout)["result"], "PASS")

        bad_proc = subprocess.run(
            [sys.executable, str(CHECKER), "--repo", str(self.repo), "--branch", "tc/pr-OTHER", "--base", "develop", "--json"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(bad_proc.returncode, 2)
        self.assertIn("tc/pr-9054", bad_proc.stderr)

    def test_review_worktree_offline_falls_back_to_head(self):
        self._rename_tc_branch_to_review()
        git(self.repo, "config", "branch.CBRD-27460-pr-5588.cubrid-role", "review")
        rc, data = self.run_check(branch="tc/pr-9054")
        self.assertEqual(rc, 0, data["findings"])
        self.assertEqual(data["result"], "PASS")
        self.assertIn("HEAD", data["branch"])


if __name__ == "__main__":
    unittest.main()
