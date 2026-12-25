import re

import yaml


class _ChargeurYaml(yaml.SafeLoader):
    """YAML 1.2 : PyYAML suit la version 1.1, où « no » veut dire faux, « 12:30 » vaut 750 et « 01000 » vaut 512."""
    yaml_implicit_resolvers = {}


for _type, _motif, _debuts in (
        ("null", r"~|null|Null|NULL|", ["~", "n", "N", ""]),
        ("bool", r"true|True|TRUE|false|False|FALSE", list("tTfF")),
        ("int", r"[-+]?(0|[1-9][0-9]*)|0o[0-7]+|0x[0-9a-fA-F]+", list("-+0123456789")),
        ("float", r"[-+]?(\.[0-9]+|(0|[1-9][0-9]*)(\.[0-9]*)?)([eE][-+]?[0-9]+)?", list("-+0123456789.")),
        ("merge", r"<<", ["<"])):
    _ChargeurYaml.add_implicit_resolver(f"tag:yaml.org,2002:{_type}", re.compile(rf"(?:{_motif})$"), _debuts)
