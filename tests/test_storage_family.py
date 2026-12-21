"""Storage isolation, deletion and family sharing access."""

from datetime import datetime, timedelta

from letterlens import family, samples, storage


def setup():
    space = storage.ensure_space(None)
    letter = storage.save_letter(space, samples.sample_result("payment", "en"))
    member = storage.add_member(space, "Wei Ming", "son", "+65 9000 0000")
    return space, letter, member


def test_spaces_are_private():
    a, letter, _ = setup()
    b = storage.ensure_space(None)
    assert storage.get_letter(b, letter) is None and storage.list_letters(b) == []
    assert storage.ensure_space("made-up-space-id-123") != "made-up-space-id-123"


def test_share_shows_only_ticked_fields_and_never_letter_text():
    space, letter, member = setup()
    token = storage.create_share(space, letter, member, ["summary", "actions"])
    shared = storage.open_share(token)
    view = family.shared_view(shared["letter"], shared["share"]["fields"])
    assert "summary" in view and "actions" in view and "amounts" not in view and "deadlines" not in view
    assert "pages" not in view and "1234567" not in str(view)


def test_revoked_expired_and_wrong_links_fail():
    space, letter, member = setup()
    token = storage.create_share(space, letter, member, ["summary"])
    assert storage.open_share("x" * 22) is None
    storage.revoke_share(space, token)
    assert storage.open_share(token) is None
    token2 = storage.create_share(space, letter, member, ["summary"])
    with storage.db() as con:
        con.execute("UPDATE ll_shares SET expires=? WHERE token=?", ((datetime.now() - timedelta(days=1)).isoformat(), token2))
    assert storage.open_share(token2) is None
    assert not storage.add_activity(token2, "note", "hi")


def test_family_activity_reaches_owner_and_removing_member_stops_sharing():
    space, letter, member = setup()
    token = storage.create_share(space, letter, member, ["actions"])
    assert storage.add_activity(token, "reviewed")
    assert storage.list_activity(space)[0]["member_name"] == "Wei Ming"
    storage.remove_member(space, member)
    assert storage.open_share(token) is None


def test_delete_letter_and_everything():
    space, letter, member = setup()
    storage.create_share(space, letter, member, ["summary"])
    storage.delete_letter(space, letter)
    assert storage.get_letter(space, letter) is None and storage.list_shares(space) == []
    storage.save_letter(space, samples.sample_result("scam", "en"))
    storage.delete_space_data(space)
    assert storage.list_letters(space) == [] and storage.list_members(space) == []


def test_done_steps_saved():
    space, letter, _ = setup()
    storage.set_done(space, letter, [1, 0, 1])
    assert storage.get_letter(space, letter)["done"] == [0, 1]


def test_no_photos_in_database():
    space, letter, _ = setup()
    with storage.db() as con:
        row = con.execute("SELECT result FROM ll_letters WHERE id=?", (letter,)).fetchone()
    assert "base64" not in row["result"] and "image" not in row["result"]
