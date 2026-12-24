"""Versioned, Blender-independent settings."""
from dataclasses import asdict, dataclass, fields, replace
import json
from pathlib import Path

VERSION = "0.1.0"
SCHEMA = 1


@dataclass(frozen=True)
class Config:
    seed: int = 58
    preset: str = "PRIME"
    span: int = 172
    districts: int = 2
    density: float = .68
    height: int = 126
    vertical: float = .72
    horizontal: float = .78
    complexity: float = .78
    variation: float = .78
    depth: int = 2
    bridges: float = .75
    transit: float = .85
    elevators: float = .75
    pedestrian: float = .68
    supports: float = .75
    courtyards: float = .80
    vegetation: float = .73
    gardens: float = .87
    palette: str = "PORCELAIN"
    weathering: float = .37
    light: str = "GOLDEN"
    atmosphere: float = .30
    details: float = .80
    interiors: bool = True
    tier: str = "STANDARD"
    sharing: bool = True
    foliage: float = .75
    budget: int = 14000

    def checked(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if field.name in LIMITS:
                low, high = LIMITS[field.name]
                numeric = type(value) in (int, float) if field.type is float else type(value) is int
                if not numeric or not low <= value <= high:
                    raise ValueError(f"{field.name} must be between {low} and {high}")
            elif field.name in CHOICES:
                if not isinstance(value, str) or value not in CHOICES[field.name]:
                    raise ValueError(f"Unknown {field.name}: {value}")
            elif type(value) is not field.type:
                raise ValueError(f"Invalid type for {field.name}")
        if self.height < 52:
            raise ValueError("Height must accommodate both public decks")
        return self

    def encode(self):
        self.checked()
        return json.dumps({"schema": SCHEMA, "settings": asdict(self)}, indent=2, sort_keys=True)

    @classmethod
    def decode(cls, payload):
        doc = json.loads(payload)
        if not isinstance(doc, dict) or set(doc) != {"schema", "settings"} or type(doc["schema"]) is not int or doc["schema"] != SCHEMA:
            raise ValueError("Unsupported configuration schema")
        settings = doc["settings"]
        if not isinstance(settings, dict) or set(settings) != set(asdict(cls())):
            raise ValueError("Configuration must contain the complete schema-1 settings")
        return cls(**settings).checked()

    def save(self, path):
        Path(path).write_text(self.encode() + "\n", encoding="utf-8")


PRESETS = {
    "PRIME": ("FRACTAL Prime", {}, (5, 7.2, 1.0, "pod_res")),
    "SKYBORNE": ("Skyborne", dict(height=174, span=180, density=.47, bridges=.96,
                                 vertical=.97, transit=.58, vegetation=.57), (4, 8.6, .86, "pod_obs")),
    "EDEN": ("Eden", dict(height=99, span=194, density=.57, courtyards=.98, gardens=.99,
                         vegetation=.99, transit=.58, light="DAY"), (5, 7.8, 1.02, "pod_obs")),
    "NEXUS": ("Industrial Nexus", dict(height=108, span=163, density=.92, transit=1.,
                                      gardens=.32, vegetation=.23, palette="FOUNDRY"), (6, 6.8, .94, "pod_work")),
    "CITADEL": ("Citadel", dict(height=138, span=195, density=.63, supports=1.,
                               horizontal=.57, palette="BASALT", light="CLOUD"), (4, 9.5, 1.23, "pod_civic")),
    "FRONTIER": ("Frontier", dict(districts=1, height=64, span=146, density=.30, transit=.24,
                                 bridges=.50, complexity=.56, depth=1, gardens=.65), (3, 7.7, .76, "pod_work")),
}

LIMITS = {name: (0., 1.) for name in (
    "density vertical horizontal complexity variation bridges transit elevators pedestrian supports "
    "courtyards vegetation gardens weathering atmosphere details foliage").split()}
LIMITS.update(seed=(0, 2**31-1), span=(132, 320), districts=(1, 6), height=(52, 220),
              depth=(0, 3), budget=(250, 40000))
CHOICES = {
    "preset": {key: value[0] for key, value in PRESETS.items()},
    "palette": {"PORCELAIN": "Porcelain", "FOUNDRY": "Foundry", "BASALT": "Basalt"},
    "light": {"DAY": "Daylight", "GOLDEN": "Golden Hour", "CLOUD": "Overcast",
              "NIGHT": "Night", "BLUE": "Blue Hour"},
    "tier": {"PREVIEW": "Preview", "STANDARD": "Standard", "CINEMATIC": "Cinematic"},
}


def preset(name, seed=58):
    return replace(Config(), preset=name, seed=seed, **PRESETS[name][1]).checked()
