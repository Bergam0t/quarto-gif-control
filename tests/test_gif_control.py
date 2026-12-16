"""gif-control: GIFs play a set number of times, then hold their last frame."""

import hashlib

from conftest import FIXTURES, expect

GIF = "fixtures/red-blue.gif"

BODY = f"""
## One

![]({GIF}){{#once .play-once}}
![]({GIF}){{#twice gif-plays=2}}
![]({GIF}){{#plain}}
![]({GIF}){{#loop gif-plays=loop}}
![]({GIF}){{#bad gif-plays=sometimes}}

## Two

Nothing here.

## Fragment

::: {{.fragment}}
![]({GIF}){{#later .play-once}}
:::

## Whole slide {{.play-once}}

![]({GIF}){{#slide-wide}}
![](fixtures/missing.gif){{#missing}}
"""


def replay(deck, selector):
    deck.page.evaluate(
        "(s) => Reveal.getPlugin('gif-control').replay(document.querySelector(s))", selector
    )


def red_runs(colours):
    return colours.count("red")


def test_play_once_holds_the_last_frame(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    replay(deck, "#once")
    colours = deck.colours("#once", 1.5)
    assert red_runs(colours) == 1 and colours[-1] == "blue", colours
    assert deck.colours("#once", 0.8) == ["blue"]


def test_gif_plays_sets_the_number_of_plays(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#twice")
    replay(deck, "#twice")
    colours = deck.colours("#twice", 2.2)
    assert red_runs(colours) == 2 and colours[-1] == "blue", colours


def test_unmarked_and_loop_gifs_keep_looping(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    for selector in ("#plain", "#loop"):
        assert deck.src(selector) == GIF
        assert red_runs(deck.colours(selector, 1.5)) >= 2


def test_bad_gif_plays_warns_and_loops(site, deck):
    warnings = []
    deck.page.on("console", lambda m: m.type == "warning" and warnings.append(m.text))
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    assert deck.src("#bad") == GIF
    assert any("gif-plays should be a number or loop" in w for w in warnings), warnings


def test_returning_to_the_slide_restarts_it(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    deck.page.wait_for_timeout(1000)
    assert deck.colour("#once") == "blue"
    deck.go(2)
    deck.go(1)
    colours = deck.colours("#once", 1.2)
    assert colours[-1] == "blue" and red_runs(colours) == 1, colours


def test_click_replays(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    deck.page.wait_for_timeout(1000)
    expect(deck.page.locator("#once")).to_have_class("play-once gif-control-replay")
    deck.page.click("#once")
    colours = deck.colours("#once", 1.2)
    assert red_runs(colours) == 1 and colours[-1] == "blue", colours


def test_click_does_nothing_when_turned_off(site, deck):
    url = site.render("no-click", BODY, "gif-control:\n  replay-on-click: false")
    deck.open(url)
    deck.go(1)
    deck.wait_until_controlled("#once")
    deck.page.wait_for_timeout(1000)
    expect(deck.page.locator("#once")).not_to_have_class("gif-control-replay")
    src = deck.src("#once")
    deck.page.click("#once")
    assert deck.colours("#once", 1.0) == ["blue"]
    assert deck.src("#once") == src


def test_gif_in_a_fragment_starts_when_shown(site, deck):
    deck.open(site.render("main", BODY))
    deck.go(3)
    deck.page.wait_for_timeout(1000)
    assert deck.src("#later") == GIF  # not started while hidden
    deck.page.evaluate("Reveal.next()")
    deck.wait_until_controlled("#later")
    colours = deck.colours("#later", 1.2)
    assert colours[0] == "red" and colours[-1] == "blue" and red_runs(colours) == 1, colours


def test_class_on_a_slide_applies_to_its_gifs(site, deck):
    warnings = []
    deck.page.on("console", lambda m: m.type == "warning" and warnings.append(m.text))
    deck.open(site.render("main", BODY))
    deck.go(4)
    deck.wait_until_controlled("#slide-wide")
    colours = deck.colours("#slide-wide", 1.2)
    assert colours[-1] == "blue" and red_runs(colours) == 1, colours
    # A GIF that can't be fetched is left as it is, with a warning
    assert deck.src("#missing") == "fixtures/missing.gif"
    assert any("leaving" in w and "missing.gif" in w for w in warnings), warnings


def test_deck_default_from_yaml(site, deck):
    url = site.render("default-once", BODY, "gif-control:\n  plays: 1")
    deck.open(url)
    deck.go(1)
    deck.wait_until_controlled("#plain")
    deck.page.wait_for_timeout(1000)
    assert deck.colours("#plain", 0.8) == ["blue"]
    assert deck.src("#loop") == GIF
    assert red_runs(deck.colours("#loop", 1.5)) >= 2


def test_gif_files_are_unchanged(site, deck):
    before = hashlib.sha256((FIXTURES / "red-blue.gif").read_bytes()).hexdigest()
    deck.open(site.render("main", BODY))
    deck.go(1)
    deck.wait_until_controlled("#once")
    served = deck.page.evaluate(
        """async () => {
          const bytes = await (await fetch('fixtures/red-blue.gif')).arrayBuffer();
          const hash = await crypto.subtle.digest('SHA-256', bytes);
          return [...new Uint8Array(hash)].map((b) => b.toString(16).padStart(2, '0')).join('');
        }"""
    )
    assert served == before
