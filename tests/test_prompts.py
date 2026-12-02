from rowsetta.linking import link, load_glossary
from rowsetta.prompts import build_messages, build_repair_messages
from rowsetta.settings import Settings
from rowsetta.types import LinkedQuestion

GLOSSARY = load_glossary(Settings().glossary_path)
QUESTION = "2011 yılında İrlanda'ya kaç fatura kesildi?"  # D002, also a prompt example


def test_glossary_methods_send_the_linked_values_and_examples():
    messages = build_messages(link("2011'in ilk çeyreğinde İrlanda'ya iade tutarı", GLOSSARY))

    assert messages[0]["role"] == "system"
    assert "invoice_count = COUNT(DISTINCT CASE WHEN net_qty > 0" in messages[0]["content"]
    question = messages[-1]
    assert question["role"] == "user"
    assert "2011'in ilk çeyreğinde İrlanda'ya iade tutarı" in question["content"]
    assert "EIRE" in question["content"]
    assert "2011-01-01 00:00:00" in question["content"] and "2011-04-01 00:00:00" in question["content"]
    assert "credit" in question["content"]
    examples = [message for message in messages[1:-1] if message["role"] == "assistant"]
    assert len(examples) >= 3


def test_the_linked_metric_comes_with_its_sql():
    # With the definition only in the system prompt, qwen2.5-coder still counted cancellation invoices (D002).
    messages = build_messages(link(QUESTION, GLOSSARY))
    assert "invoice_count = COUNT(DISTINCT CASE WHEN net_qty > 0 THEN invoice_no END)" in messages[-1]["content"]


def test_a_question_is_never_its_own_example():
    messages = build_messages(link(QUESTION, GLOSSARY))
    assert sum(QUESTION in message["content"] for message in messages) == 1


def test_method_b_sends_only_the_question_and_schema():
    messages = build_messages(LinkedQuestion(text="2011 yılında İrlanda'ya kaç fatura kesildi?"), use_glossary=False)

    assert [message["role"] for message in messages] == ["system", "user"]
    text = "\n".join(message["content"] for message in messages)
    assert "CREATE TABLE sales" in text
    assert "EIRE" not in text
    assert "invoice_count =" not in text


def test_repair_messages_carry_the_failed_sql_and_error():
    linked = link(QUESTION, GLOSSARY)
    messages = build_repair_messages(linked, "SELECT missing FROM sales", "no such column: missing")

    assert messages[:-1] == build_messages(linked)
    assert messages[-1]["role"] == "user"
    assert "SELECT missing FROM sales" in messages[-1]["content"]
    assert "no such column: missing" in messages[-1]["content"]
