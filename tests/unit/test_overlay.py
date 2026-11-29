import pytest

from keyboard_re.ui.controller import AppController
from keyboard_re.ui.layout_data import KEY_BY_ID
from keyboard_re.ui.overlay import KeyOverlay, short_binding_name


@pytest.fixture
def ctl():
    c = AppController()
    assert c.connect(use_mock=True)
    yield c
    c.disconnect()


def slot(key_id):
    return KEY_BY_ID[key_id].switch_slot


def test_unchanged_key_shows_its_own_label(ctl):
    ctl.set_active_tab("remap")
    ov = ctl.get_key_overlay(slot("A"))
    assert ov == KeyOverlay(main="A")


def test_remapped_key_shows_new_binding_and_factory_label(ctl):
    ctl.set_active_tab("remap")
    assert ctl.set_key_binding(slot("A"), 0x05, layer=1)  # B
    ov = ctl.get_key_overlay(slot("A"))
    assert ov.main == "B"
    assert ov.sub == "A"
    assert ov.pending is True


def test_remap_stays_visible_after_apply(ctl):
    ctl.set_active_tab("remap")
    ctl.set_key_binding(slot("A"), 0x05, layer=1)
    assert ctl.apply_changes(confirmed=True).is_success
    ov = ctl.get_key_overlay(slot("A"))
    assert ov.main == "B" and ov.sub == "A"
    assert ov.pending is False


def test_unbound_key_is_crossed(ctl):
    ctl.set_active_tab("remap")
    ctl.unbind_key(slot("CAPSLOCK"), layer=1)
    ov = ctl.get_key_overlay(slot("CAPSLOCK"))
    assert ov.crossed is True
    assert ov.sub == "Caps"


def test_fn_layer_shows_fn_bindings(ctl):
    ctl.set_active_tab("remap")
    ctl.set_active_remap_layer(2)
    # factory Fn layer: Backspace -> ScrollLock, Up -> backlight brighter
    assert ctl.get_key_overlay(slot("BACKSPACE")).main == "ScrLk"
    assert ctl.get_key_overlay(slot("UP")).main == "LED+"


def test_hall_tab_shows_actuation_on_every_key(ctl):
    ctl.set_active_tab("hall")
    ctl.set_hall_parameters({slot("W")}, actuation_mm=0.40)
    w = ctl.get_key_overlay(slot("W"))
    other = ctl.get_key_overlay(slot("P"))
    assert w.badge == "0.40"
    assert w.pending is True
    assert other.badge  # unmodified keys still show their depth
    assert w.fill and other.fill and w.fill != other.fill


def test_hall_rt_marker(ctl):
    ctl.set_active_tab("hall")
    ctl.set_hall_rt_enabled({slot("D")}, True)
    assert ctl.get_key_overlay(slot("D")).badge.startswith("RT ")


def test_other_tabs_plain_label(ctl):
    ctl.set_active_tab("settings")
    assert ctl.get_key_overlay(slot("A")) == KeyOverlay(main="A")


@pytest.mark.parametrize(
    "name,expected",
    [("LShift", "Shift"), ("PageUp", "PgUp"), ("Escape", "Esc"), ("UpArrow", "↑"), (";:", "; :"), ("Q", "Q")],
)
def test_short_names(name, expected):
    assert short_binding_name(name) == expected


def test_fn_layer_key_sending_itself_shows_plain_label(ctl):
    ctl.set_active_tab("remap")
    ctl.set_active_remap_layer(2)
    assert ctl.get_key_overlay(slot("LSHIFT")) == KeyOverlay(main="L-Shift")


def test_firmware_default_record_shows_factory_label(ctl):
    from keyboard_re.protocol.keymap import KeyRemapRecord

    ctl.set_active_tab("remap")
    a = KEY_BY_ID["A"]
    ctl.working_profile.remap.slots[a.remap_slot] = KeyRemapRecord(page_type=0x02)  # 02 00 00 00
    ov = ctl.get_key_overlay(a.switch_slot)
    assert ov.main == "A" and ov.sub == "" and not ov.crossed
