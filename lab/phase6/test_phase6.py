import json
import pytest
from backend.development import reviewed
from backend.dl_verifier import METRICS_PATH, rule_status
from backend.extractor import extract_candidates


def spans(text):
    rows,_=extract_candidates(text)
    assert all(text[c.start:c.end]==c.quote for c in rows)
    return {(c.quote,rule_status(text,c),c.is_negated) for c in rows}


@pytest.mark.parametrize("text",[
    "No decision on checkout.", "Maybe no login.", "Can we include a blog?",
    "The budget is ₹25,000 but finance says ₹35,000.",
    "Launch on 10 April but the email says 12 May.",
    "Shayad payments bhi.",
])
def test_not_confirmed(text):
    result=spans(text)
    assert result and all(x[1]=="unclear" for x in result)


def test_narrow_exclusion():
    assert spans("No login, but include a search bar.")=={
        ("No login","confirmed",True),("a search bar","confirmed",False)}


def test_local_qualifier():
    s=spans("Want Stripe checkout and maybe customer accounts.")
    assert ("Stripe checkout","confirmed",False) in s
    assert ("maybe customer accounts","unclear",False) in s


def test_independent_deadlines():
    s=spans("First draft on Monday and delivery on Friday.")
    assert all((day,"confirmed",False) in s for day in ("Monday","Friday"))


@pytest.mark.parametrize("item",["a PDF proof","a Hindi translation","push notifications","a date filter"])
def test_deliverables(item):
    assert (item,"confirmed",False) in spans("Please include "+item+".")


def test_training_data():
    data=list(reviewed())
    assert len(data)==5000
    m=json.loads(METRICS_PATH.read_text())
    train,val=set(m["train_groups"]),set(m["validation_groups"])
    assert not train & val
    assert len(train)==96 and len(val)==24 and all(r['family_id'] in train|val for r in data)
    assert all(x.startswith(('S-','br-')) for x in train|val)
    assert m['train_samples']+m['val_samples']==15192


def test_post_freeze_contrast():
    s=spans("Stripe checkout is essential but customer profiles would be nice to have.")
    assert ("Stripe checkout","confirmed",False) in s
    assert ("customer profiles would be nice to have","unclear",False) in s
