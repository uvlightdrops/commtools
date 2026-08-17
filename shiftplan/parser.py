from __future__ import annotations

from pathlib import Path

import yaml

from shiftplan.models import ScheduleInput

_CURRENT_FILE: Path | None = None


class IncludeLoader(yaml.SafeLoader):
    current_file: Path | None = None

    def __init__(self, stream):
        super().__init__(stream)
        self.current_file = _CURRENT_FILE


def _load_yaml_file(path: Path):
    global _CURRENT_FILE
    with path.open("r", encoding="utf-8") as handle:
        content = handle.read()

    _CURRENT_FILE = path
    return yaml.load(content, Loader=IncludeLoader) or {}


def _include_constructor(loader: IncludeLoader, node: yaml.Node):
    if not isinstance(node, yaml.ScalarNode):
        raise TypeError("!include expects a scalar file path")

    include_value = loader.construct_scalar(node)
    if loader.current_file is None:
        raise ValueError("!include requires a file context")

    include_path = (loader.current_file.parent / include_value).resolve()
    return _load_yaml_file(include_path)


IncludeLoader.add_constructor("!include", _include_constructor)


def load_schedule_input(path: Path) -> ScheduleInput:
    raw_data = _load_yaml_file(path)
    return ScheduleInput.model_validate(raw_data)
