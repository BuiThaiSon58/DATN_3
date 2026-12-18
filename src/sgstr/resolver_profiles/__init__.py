"""Named SG-STR E2 configurations."""

from . import a, ab, abc, baseline, semantic_v1, semantic_v2, semantic_v3

E2_CONFIGS = {
    module.CONFIG.name: module.CONFIG
    for module in (baseline, a, ab, abc, semantic_v1, semantic_v2, semantic_v3)
}
