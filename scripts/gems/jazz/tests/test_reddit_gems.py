from scripts.gems.jazz.reddit_gems import is_gem_thread, leads_from_thread


def test_gem_titles_match():
    for t in [
        "What's your underrated Blue Note release?",
        "Hidden gems from the 70s",
        "Overlooked ECM records",
        "Deep cuts you love",
        "Lesser-known hard bop",
        "Albums that are slept on",
    ]:
        assert is_gem_thread(t), t


def test_ordinary_titles_do_not_match():
    for t in ["Music room in Dave Brubeck's home", "Best Coltrane album?"]:
        assert not is_gem_thread(t), t


def test_leads_carry_thread_url_and_title():
    thread = {"title": "Underrated Blue Note", "url": "https://reddit.com/r/Jazz/x"}
    out = leads_from_thread(thread, [{"artist": "Andrew Hill", "album": "Smoke Stack"}])
    assert out[0]["artist"] == "Andrew Hill"
    assert out[0]["evidence"][0] == {
        "source": "reddit_gem",
        "url": "https://reddit.com/r/Jazz/x",
        "note": "Underrated Blue Note",
    }
