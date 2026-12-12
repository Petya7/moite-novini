import unittest
from group import assign_groups

def item(source, title, summary="", lang="en", cat="world", date="2026-12-05T08:00:00+00:00"):
    return {"source": source, "title": title, "summary": summary, "lang": lang, "cat": cat, "date": date, "url": f"https://{source}.test/{title}"}

STORY = [item("BBC", "Pilot rescued after US fighter jet downed in Strait of Hormuz"),
         item("NYT", "Air Force Pilot Rescued After F-16 Jet Crashes Into Strait of Hormuz", "The pilot was picked up by a drone boat."),
         item("CNBC", "Oil jumps as US jet is downed near the Strait of Hormuz")]
OTHER = [item("BBC", "Notre Dame unveils new stained-glass windows"), item("Guardian", "Why Cubans scavenge goods on a beach")]
WORDS = "volcano harbour senate violin glacier tariff comet orchard railway dentist lantern pension".split()
FILLER = [item("X%d" % i, f"{w} {w}s{i} {WORDS[(i + 5) % 12]}x{i}") for i, w in enumerate(WORDS)]

class GroupTests(unittest.TestCase):
    def groups(self, items, **kw):
        out = assign_groups(items, **kw)
        by = {}
        for n in out:
            by.setdefault(n.get("group"), []).append(n)
        return out, by

    def test_same_story_from_different_sites_is_one_group_with_one_lead(self):
        out, by = self.groups(STORY[:2] + OTHER + FILLER)
        members = [n for k, v in by.items() if k for n in v]
        self.assertEqual(sorted(n["source"] for n in members), ["BBC", "NYT"])
        self.assertEqual(sum(bool(n.get("lead")) for n in members), 1)

    def test_lead_prefers_official_source_then_a_summary(self):
        a, b = item("CNBC", "Gemini 4 Live launches with live translation", "Google launches it."), item("Google", "Introducing Gemini 4 Live and live translation")
        out, _ = self.groups([a, b] + FILLER, official={"Google"})
        self.assertEqual([n["source"] for n in out if n.get("lead")], ["Google"])
        out, _ = self.groups(STORY[:2] + FILLER)
        self.assertEqual([n["source"] for n in out if n.get("lead")], ["NYT"])

    def test_different_stories_stay_apart(self):
        _, by = self.groups(OTHER + STORY[:1] + FILLER)
        self.assertEqual([k for k in by if k], [])

    def test_same_site_language_category_or_two_days_apart_never_merge(self):
        base = STORY[0]
        same_site = dict(STORY[1], source="BBC")
        other_lang = dict(STORY[1], lang="bg")
        other_cat = dict(STORY[1], cat="fin")
        late = dict(STORY[1], date="2026-12-08T08:00:00+00:00")
        for twin in (same_site, other_lang, other_cat, late):
            _, by = self.groups([base, twin] + FILLER)
            self.assertEqual([k for k in by if k], [], twin)

    def test_bulgarian_endings_do_not_matter(self):
        a = item("Nova", "Приеха бащата на Илон Мъск в болница в Рим", lang="bg")
        b = item("БНТ", "Бащата на Илон Мъск беше приет в болница в Рим", lang="bg")
        _, by = self.groups([a, b] + FILLER)
        self.assertEqual(len([k for k in by if k]), 1)

    def test_old_group_marks_are_recomputed(self):
        stale = dict(OTHER[0], group="g9", lead=True)
        out = assign_groups([stale] + FILLER)
        self.assertNotIn("group", out[0])
        self.assertNotIn("lead", out[0])

if __name__ == "__main__":
    unittest.main()
