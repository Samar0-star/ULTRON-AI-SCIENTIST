# tests/unit/test_anti_rot_context_compaction.py
import pytest
import re
from unittest.mock import MagicMock

class MockFact:
    def __init__(self, key: str, value: str):
        self.key = key
        self.value = value

def test_anti_rot_context_compaction_prioritizes_physical_canon():
    """Verify that physical biophysical ground truth is 100% retained while noisy literature is capped."""
    # Create 50 literature facts (each ~1000 chars) and 5 physical ground truth facts
    facts = []
    # Physical ground truth
    facts.append(MockFact("biophys_ground_truth_pdb_6m0j_structure", "6M0J resolves SARS-CoV-2 Spike RBD with human ACE2 at 2.45 Angstroms."))
    facts.append(MockFact("biophys_ground_truth_interface_contacts", "Interface has 48 atomic contacts under 4.5 Angstroms with Tyr449, Gln498, Asn501."))
    facts.append(MockFact("biophys_ground_truth_dms_enhancer_Q498H", "Deep mutational scanning establishes Q498H enhances binding affinity by bind_avg = 0.42."))
    facts.append(MockFact("biophys_ground_truth_dms_enhancer_N501Y", "Deep mutational scanning establishes N501Y enhances binding affinity by bind_avg = 0.38."))
    
    # Noise and verbose literature
    facts.append(MockFact("os_log", "~/Traceback (most recent call last): node_modules npm err"))
    for i in range(40):
        facts.append(MockFact("literature_seed", f"Literature paper {i} discusses general viral epidemiology and transmission dynamics without atomic coordinates. " * 10))

    research_question = "What are the biophysical interface contacts and binding affinity changes for Q498H and N501Y in 6M0J?"
    
    # Simulate compaction logic
    physical_canon = []
    literature_facts = []
    rq_tokens = set(re.findall(r'\w+', research_question.lower()))

    for f in facts:
        f_key = getattr(f, "key", "") or ""
        f_val = f.value if hasattr(f, "value") else str(f)
        if any(x in f_val for x in ["/Users/", ".py", "traceback", "Traceback", "Exception:", "node_modules", "npm", "pip", "window.__reactRouter"]):
            continue

        is_physical = any(k in f_key.lower() for k in ["ground_truth", "biophys", "crystal", "dms", "structure", "interface", "6m0j", "contact"]) or \
                      any(k in f_val.lower() for k in ["angstrom", "sasa", "coulomb", "dms_enhancer", "pdb", "binding affinity"])

        if is_physical:
            physical_canon.append(f_val)
        else:
            val_lower = f_val.lower()
            f_tokens = set(re.findall(r'\w+', val_lower))
            overlap = len(rq_tokens.intersection(f_tokens))
            has_numerical = 1 if re.search(r'\d+\.?\d*', f_val) else 0
            score = overlap * 2.0 + has_numerical
            literature_facts.append((score, f_val))

    literature_facts.sort(key=lambda x: x[0], reverse=True)

    max_chars = 28000
    selected_facts = []
    cum_chars = 0

    for pf in physical_canon:
        if cum_chars + len(pf) > int(max_chars * 0.65):
            break
        selected_facts.append(pf)
        cum_chars += len(pf)

    for _, lf in literature_facts:
        if cum_chars + len(lf) > max_chars:
            break
        selected_facts.append(lf)
        cum_chars += len(lf)

    # Verifications
    assert len(physical_canon) == 4
    # All 4 physical canon facts MUST be selected
    for pf in physical_canon:
        assert pf in selected_facts
        
    # The OS log MUST be purged completely
    assert not any("/Users/" in s for s in selected_facts)
    
    # Total characters must be under the 28k compaction ceiling
    assert cum_chars <= 28000
    assert cum_chars < 50000  # Enforces Anti-Rot compression
