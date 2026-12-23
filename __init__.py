__version__ = "2.5.6"

# AGIX-BREADCRUMB-ENTRY: continuity anchors survive even if chat context does not.
# Some focused research branches intentionally omit the full AGIX runtime package.
# Keep the repository root importable without masking failures inside an installed
# AGIX package.
try:
    from agix.continuity import continuity_manifest, recovery_prompt  # noqa: E402,F401
except ModuleNotFoundError as exc:
    if exc.name != "agix":
        raise
    continuity_manifest = None
    recovery_prompt = None
