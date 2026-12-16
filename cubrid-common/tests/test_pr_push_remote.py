from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
COMMON_SH = SKILL_ROOT / "scripts" / "cubrid-common.sh"


class PrPushRemoteTests(unittest.TestCase):
    def init_repo(
        self,
        root: Path,
        *,
        branch: str = "CBRD-28051",
        remotes: dict[str, str] | None = None,
        config: dict[str, str] | None = None,
    ) -> Path:
        repo = root / "repo"
        repo.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", branch], cwd=repo, check=True)
        subprocess.run(
            ["git", "config", "user.name", "Test"],
            cwd=repo,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo,
            check=True,
        )
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True)
        for name, url in (remotes or {}).items():
            subprocess.run(["git", "remote", "add", name, url], cwd=repo, check=True)
        for key, value in (config or {}).items():
            subprocess.run(["git", "config", key, value], cwd=repo, check=True)
        return repo

    def run_resolve(
        self,
        repo: Path,
        *args: str,
        env_override: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        if env_override:
            env.update(env_override)
        return subprocess.run(
            [
                "bash",
                "-c",
                f'source "{COMMON_SH}" && cubrid_resolve_pr_push_remote "$@"',
                "--",
                *args,
            ],
            cwd=repo,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_head_owner_vimkim_picks_vk_over_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
            )
            res = self.run_resolve(repo, "--head-owner", "vimkim")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "vk")

    def test_head_owner_vimkim_fails_closed_when_push_remote_is_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
                config={"branch.CBRD-28051.pushRemote": "origin"},
            )
            res = self.run_resolve(repo, "--head-owner", "vimkim")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("does not match PR headRepositoryOwner", res.stderr)

    def test_head_owner_cubrid_picks_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                branch="feature/oos-merge",
                remotes={
                    "origin": "https://github.com/CUBRID/cubrid.git",
                    "vk": "https://github.com/vimkim/cubrid.git",
                },
            )
            res = self.run_resolve(repo, "--head-owner", "CUBRID")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "origin")

    def test_ticket_branch_with_origin_push_remote_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
                config={"branch.CBRD-28051.pushRemote": "origin"},
            )
            res = self.run_resolve(repo)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("CUBRID/cubrid for non-feature branch", res.stderr)

    def test_ticket_branch_with_vk_push_remote_succeeds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
                config={"branch.CBRD-28051.pushRemote": "vk"},
            )
            res = self.run_resolve(repo)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "vk")

    def test_ticket_branch_without_push_remote_uses_vk_or_fails_if_only_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            only_origin = self.init_repo(
                tmp_path / "a",
                remotes={"origin": "git@github.com:CUBRID/cubrid.git"},
            )
            res_fail = self.run_resolve(only_origin)
            self.assertNotEqual(res_fail.returncode, 0)
            self.assertIn("Cannot safely infer fork push remote", res_fail.stderr)

            with_vk = self.init_repo(
                tmp_path / "b",
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
            )
            res_ok = self.run_resolve(with_vk)
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            self.assertEqual(res_ok.stdout.strip(), "vk")

    def test_feature_branch_without_push_remote_picks_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.init_repo(
                Path(tmp),
                branch="feature/oos-merge",
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
            )
            res = self.run_resolve(repo)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "origin")

    def test_pr_flag_queries_gh_head_repository_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = self.init_repo(
                tmp_path,
                remotes={
                    "origin": "git@github.com:CUBRID/cubrid.git",
                    "vk": "git@github.com:vimkim/cubrid.git",
                },
            )
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            gh = bin_dir / "gh"
            gh.write_text(
                "#!/bin/sh\n"
                "echo 'vimkim'\n",
                encoding="utf-8",
            )
            gh.chmod(0o755)
            res = self.run_resolve(
                repo,
                "--pr",
                "8888",
                env_override={"PATH": f"{bin_dir}:{os.environ['PATH']}"},
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout.strip(), "vk")


if __name__ == "__main__":
    unittest.main()
