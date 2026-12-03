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
    assert previous.keywords == ["haste", "direct"]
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
