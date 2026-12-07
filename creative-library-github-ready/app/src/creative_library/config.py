from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class ProjectConfig:
    root: Path
    app_dir: Path
    resources_dir: Path
    vault_dir: Path
    workbench_dir: Path
    data_dir: Path
    logs_dir: Path
    backups_dir: Path

    @classmethod
    def discover(cls, root: str | Path | None = None) -> "ProjectConfig":
        config_file = Path(__file__).resolve()
        app_dir = config_file.parents[2]
        default_root = config_file.parents[3]
        project_root = Path(root or os.environ.get("CREATIVE_LIBRARY_ROOT") or default_root)
        project_root = project_root.expanduser().resolve()
        return cls(
            root=project_root,
            app_dir=app_dir,
            resources_dir=app_dir / "resources",
            vault_dir=project_root / "vault",
            workbench_dir=project_root / "workbench",
            data_dir=project_root / "data",
            logs_dir=project_root / "logs",
            backups_dir=project_root / "backups",
        )

    def ensure_layout(self) -> None:
        directories = [
            self.vault_dir,
            self.vault_dir / ".obsidian",
            self.vault_dir / "00-inbox",
            self.vault_dir / "10-sources",
            self.vault_dir / "20-materials",
            self.vault_dir / "30-elements",
            self.vault_dir / "40-recipes",
            self.vault_dir / "50-projects",
            self.vault_dir / "60-maps",
            self.vault_dir / "80-results",
            self.vault_dir / "90-archive",
            self.vault_dir / "99-templates",
            self.vault_dir / "_assets" / "keyframes",
            self.vault_dir / "_assets" / "contact-sheets",
            self.workbench_dir / "01-evidence",
            self.workbench_dir / "02-analysis" / "trae-out",
            self.workbench_dir / "03-validated",
            self.workbench_dir / "04-approved",
            self.data_dir / "intake",
            self.data_dir / "cache",
            self.data_dir / "models",
            self.logs_dir,
            self.backups_dir,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def as_dict(self) -> dict[str, str]:
        return {
            "root": str(self.root),
            "vault": str(self.vault_dir),
            "workbench": str(self.workbench_dir),
            "data": str(self.data_dir),
            "resources": str(self.resources_dir),
        }
