import litellm
assert hasattr(litellm,"completion") and hasattr(litellm,"model_cost")
print("PASS litellm", getattr(litellm,"__version__","?"), "models priced:", len(litellm.model_cost))
