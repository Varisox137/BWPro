import pytest

from db.loader import CardDatabase


@pytest.fixture(scope="session")
def balance_db():
    return CardDatabase.load()


def _card_at(db, card_id, date):
    return db.at_date(date).cards[card_id]


def test_20210204_turn_start_armor_gain(balance_db):
    previous = _card_at(balance_db, 10010206, 20210203)
    current = _card_at(balance_db, 10010206, 20210204)

    assert previous.version == 20191212
    assert current.version == 20210204
    assert previous.abilities[0].steps[0].amount == 2
    assert current.abilities[0].steps[0].amount == 3
    assert current.effects.model_dump() == previous.effects.model_dump()
    assert current.abilities[0].when == previous.abilities[0].when == "on_turn_start"
    assert current.abilities[0].condition == previous.abilities[0].condition


def test_20210330_form_level_and_base_stats(balance_db):
    previous = _card_at(balance_db, 10011507, 20210329)
    current = _card_at(balance_db, 10011507, 20210330)

    assert previous.version == 20200120
    assert current.version == 20210330
    assert (previous.level, previous.form_power, previous.form_health) == (3, 4, 9)
    assert (current.level, current.form_power, current.form_health) == (2, 3, 5)
    excluded = {"version", "level", "form_power", "form_health"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)


@pytest.mark.parametrize(
    ("card_id", "previous_date", "date", "power", "health"),
    [
        (10011508, 20210203, 20210204, 1, 1),
        (10011606, 20210329, 20210330, 1, 1),
        (10012005, 20210329, 20210330, 1, 3),
        (10050108, 20210329, 20210330, 3, 0),
    ],
)
def test_awaken_stat_versions_preserve_rules(
        balance_db, card_id, previous_date, date, power, health):
    previous = _card_at(balance_db, card_id, previous_date)
    current = _card_at(balance_db, card_id, date)

    assert current.version == date
    assert (current.awaken_power, current.awaken_health) == (power, health)
    excluded = {"version", "awaken_power", "awaken_health"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)


@pytest.mark.parametrize(
    ("card_id", "date", "power", "health"),
    [
        (10011606, 20191212, 0, 0),
        (10050108, 20201224, 2, 0),
    ],
)
def test_corrected_awaken_release_stats(balance_db, card_id, date, power, health):
    card = _card_at(balance_db, card_id, date)

    assert card.version == date
    assert (card.awaken_power, card.awaken_health) == (power, health)


def test_20210107_combat_power_buff(balance_db):
    previous = _card_at(balance_db, 10050104, 20210106)
    current = _card_at(balance_db, 10050104, 20210107)

    assert previous.version == 20201224
    assert current.version == 20210107
    assert previous.effects.steps[0].amount == 2
    assert current.effects.steps[0].amount == 1
    assert current.effects.steps[1].model_dump() == previous.effects.steps[1].model_dump()
    assert current.effects.steps[1].on_defeat is True


def test_20210107_form_base_stats(balance_db):
    previous = _card_at(balance_db, 10050402, 20210106)
    current = _card_at(balance_db, 10050402, 20210107)

    assert previous.version == 20201224
    assert current.version == 20210107
    assert (previous.form_power, previous.form_health) == (4, 5)
    assert (current.form_power, current.form_health) == (3, 4)
    excluded = {"version", "form_power", "form_health"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)


def test_20210107_transform_stats_and_keywords(balance_db):
    previous = balance_db.at_date(20201224).shikigami[10050199]
    current = balance_db.at_date(20210107).shikigami[10050199]

    assert previous.version == 20201224
    assert current.version == 20210107
    assert (previous.power, previous.health) == (2, 0)
    assert previous.keywords == ["direct"]
    assert (current.power, current.health) == (1, 0)
    assert current.keywords == ["direct"]
    assert current.defeated_actionable is True
    assert current.cannot_block is True
    excluded = {"version", "power", "health", "keywords", "text"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)


def test_20210304_defeat_switch_energy_cost(balance_db):
    previous = _card_at(balance_db, 10050905, 20210303)
    current = _card_at(balance_db, 10050905, 20210304)

    assert previous.version == 20210207
    assert current.version == 20210304
    previous_switch = previous.abilities[2].steps[0]
    current_switch = current.abilities[2].steps[0]
    assert previous_switch.energy_cost == 1
    assert current_switch.energy_cost == 2
    assert current_switch.op == previous_switch.op == "switch_shikigami"
    assert current_switch.into == previous_switch.into == 10050999
    assert current.effects.model_dump() == previous.effects.model_dump()
    assert [ability.model_dump() for ability in current.abilities[:2]] == [
        ability.model_dump() for ability in previous.abilities[:2]
    ]
    excluded = {"version", "abilities", "text"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)


@pytest.mark.parametrize(
    ("card_id", "previous_date", "date"),
    [
        (10011102, 20191212, 20210422),
        (10011104, 20191212, 20210422),
        (10020502, 20200327, 20210422),
        (10020505, 20200327, 20210422),
        (10020603, 20200327, 20210422),
        (10020604, 20200327, 20210422),
        (10050206, 20201224, 20210422),
        (10060205, 20210330, 20210422),
        (10060206, 20210330, 20210422),
        (10060405, 20210330, 20210422),
        (10010407, 20191212, 20210520),
        (10010408, 20200423, 20210520),
        (10010903, 20200120, 20210520),
        (10010906, 20191212, 20210520),
        (10030702, 20200624, 20210520),
    ],
)
def test_balance_snapshot_versions(balance_db, card_id, previous_date, date):
    assert _card_at(balance_db, card_id, previous_date).version == previous_date
    assert _card_at(balance_db, card_id, date).version == date


@pytest.mark.parametrize(
    ("card_id", "date", "level"),
    [(10011102, 20210422, 2), (10011104, 20210422, 1),
     (10020603, 20210422, 2), (10020604, 20210422, 1)],
)
def test_20210422_card_levels(balance_db, card_id, date, level):
    assert _card_at(balance_db, card_id, date).level == level


def test_20210520_awaken_and_form_stats(balance_db):
    awaken = _card_at(balance_db, 10010407, 20210520)
    form = _card_at(balance_db, 10010903, 20210520)

    assert (awaken.awaken_power, awaken.awaken_health) == (2, 2)
    assert (form.form_power, form.form_health) == (6, 10)


@pytest.mark.parametrize(
    ("card_id", "date", "amount"),
    [(10020603, 20210422, 2), (10060206, 20210422, 0)],
)
def test_combat_power_snapshots(balance_db, card_id, date, amount):
    card = _card_at(balance_db, card_id, date)
    power_steps = [step for step in card.effects.steps if step.op == "buff_power"]

    assert len(power_steps) == 1
    assert power_steps[0].amount == amount


@pytest.mark.parametrize("card_id", [10020502, 10020505])
def test_20210422_form_energy_costs(balance_db, card_id):
    card = _card_at(balance_db, card_id, 20210422)

    assert card.abilities[0].steps[0].op == "spend_energy"
    assert card.abilities[0].steps[0].amount == 3


def test_form_versions_have_no_entry_effect(balance_db):
    for date in (20200327, 20210422):
        card = _card_at(balance_db, 10020505, date)
        assert card.effects.steps == []


def test_20210605_form_stats_preserve_rules(balance_db):
    previous = _card_at(balance_db, 10060404, 20210330)
    current = _card_at(balance_db, 10060404, 20210605)

    assert previous.version == 20210330
    assert current.version == 20210605
    assert (previous.form_power, previous.form_health) == (4, 7)
    assert (current.form_power, current.form_health) == (3, 6)
    excluded = {"version", "form_power", "form_health"}
    assert current.model_dump(exclude=excluded) == previous.model_dump(exclude=excluded)
