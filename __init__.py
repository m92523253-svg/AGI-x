__version__ = "2.5.6"

# AGIX-BREADCRUMB-ENTRY: continuity anchors survive even if chat context does not.
# The full AGI-X runtime is distributed separately from this AGI-XAT source tree.
# Keep importing this repository root safe when that optional runtime is absent.
try:
    from agix.continuity import continuity_manifest, recovery_prompt  # noqa: E402,F401
except ModuleNotFoundError as exc:
    if exc.name != "agix":
        raise
    continuity_manifest = None
    recovery_prompt = None
    continuity_available = False
else:
    continuity_available = True
