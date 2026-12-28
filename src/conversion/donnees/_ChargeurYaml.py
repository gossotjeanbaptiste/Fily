import re

import yaml

import conversion


class _ChargeurYaml(yaml.SafeLoader):
    """YAML 1.2 : PyYAML suit la version 1.1, où « no » veut dire faux, « 12:30 » vaut 750 et « 01000 » vaut 512."""
    yaml_implicit_resolvers = {}

    def get_node(self):
        """Un document, refusé si ses références (*a) recopient bien plus que ce qui est écrit : quelques lignes rempliraient le disque."""
        racine, poids = super().get_node(), {}

        def peser(n):
            if id(n) not in poids:
                poids[id(n)] = 0   # une ancre qui se contient ne tourne pas en rond
                seul = isinstance(n, yaml.ScalarNode)
                enfants = [] if seul else [x for paire in n.value for x in paire] if isinstance(n, yaml.MappingNode) else n.value
                poids[id(n)] = 1 + (len(n.value) if seul else sum(map(peser, enfants)))
            return poids[id(n)]
        if peser(racine) > max(10_000_000, 20 * len(self.buffer)):
            raise conversion.ErreurConversion("Ce YAML répète trop de fois les mêmes données : une fois converti, il serait énorme.")
        return racine


for _type, _motif, _debuts in (
        ("null", r"~|null|Null|NULL|", ["~", "n", "N", ""]),
        ("bool", r"true|True|TRUE|false|False|FALSE", list("tTfF")),
        ("int", r"[-+]?(0|[1-9][0-9]*)|0o[0-7]+|0x[0-9a-fA-F]+", list("-+0123456789")),
        ("float", r"[-+]?(\.[0-9]+|(0|[1-9][0-9]*)(\.[0-9]*)?)([eE][-+]?[0-9]+)?", list("-+0123456789.")),
        ("merge", r"<<", ["<"])):
    _ChargeurYaml.add_implicit_resolver(f"tag:yaml.org,2002:{_type}", re.compile(rf"(?:{_motif})$"), _debuts)
