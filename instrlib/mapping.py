from typing import Any, Iterator

from instrlib.handler_graph import generate_graph

class Mapping:

    def __init__(
        self, 
        mapping       : dict[tuple[str, str], Any]       = {},
        sup_event_map : dict[str | tuple[str, ...], Any] = {}, 
        cau_event_map : dict[str | tuple[str, ...], Any] = {},
    ):
        self.mapping : dict[tuple[str, str], Any] = {}
        if isinstance(mapping, dict):
            for (key, f) in mapping.items():
                self.populate(key, f)
        self.sup_event_map = sup_event_map
        self.cau_event_map = cau_event_map
        self.sup_graph     = generate_graph(self.sup_event_map)
        self.cau_graph     = generate_graph(self.cau_event_map)

    def __or__(self, other : "Mapping") -> "Mapping":
        return Mapping(
            mapping       = self.mapping       | other.mapping,
            sup_event_map = self.sup_event_map | other.sup_event_map,
            cau_event_map = self.cau_event_map | other.cau_event_map
        )
    
    def populate(self, tuple : tuple[str, str], f : Any) -> None:
        self.mapping[tuple] = f
    
    def __getitem__(self, key : tuple[str, str]) -> Any:
        if key not in self.mapping:
            Exception(f'key {key} is not in InstrMapping')
        return self.mapping[key]

    def __iter__(self):
        return iter(self.mapping)
    
