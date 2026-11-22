"""RT-J and psychometric baselines on held-out Item Response Warehouse responses."""

TABLES = {
    "borges_brazil_residency_2024_cbt": "Residency exam",
    "credentialform_lnirt": "Credentialing exam",
    "condon_2025_caq": "Creative achievement",
}
# Expected counts after dropping NA responses (checked by data.check_counts).
EXPECTED = {
    "borges_brazil_residency_2024_cbt": (3223, 120, 386760),
    "credentialform_lnirt": (1636, 200, 294480),
    "condon_2025_caq": (5650, 81, 457650),
}
RT_REVISION = "4ee4c583895304cb3529120bf86fc9e04711b4b6"
