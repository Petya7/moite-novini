"""Finds the same story reported by several sites, so the page can show it once."""
import math
import re
from collections import Counter, defaultdict
from datetime import datetime

STOP = set("""the and for with that this from have has will are was were after over new says said what how why who can
not but you your its his her they their into out about more than amid could would may now one all just says say
за на от да се че като със във при или ще са не по до към след преди тази този това има как защо какво кой коя
които който около както вече още само през при тя той те ние вие""".split())

def tokens(text):
    """Lower-case words, cut to 5 letters so that endings do not matter (encrypt, encryption)."""
    out = []
    for w in re.findall(r"[a-zа-я0-9]+", re.sub(r"\bA\.I\.?", "AI", text).lower()):
        if w not in STOP and (len(w) > 2 or w == "ai"):
            out.append(w[:5])
    return out

def assign_groups(items, official=(), threshold=0.4, hours=48, max_size=6):
    """Returns copies of items; stories reported by several sites get the same `group`,
    and the one to show gets `lead`. Needs title, summary, date, source, lang and cat."""
    items = [{k: v for k, v in n.items() if k not in ("group", "lead")} for n in items]
    titles = [Counter(tokens(n["title"])) for n in items]
    summaries = [Counter(tokens(n.get("summary", ""))) for n in items]
    df = Counter(w for t, s in zip(titles, summaries) for w in set(t) | set(s))
    idf = {w: math.log((len(items) + 1) / (c + 1)) for w, c in df.items()}
    vec = []
    for t, s in zip(titles, summaries):
        v = Counter()
        for w, c in t.items():
            v[w] += 2 * c * idf[w]  # the title says more than the summary
        for w, c in s.items():
            v[w] += c * idf[w]
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        vec.append({w: x / norm for w, x in v.items()})
    strong = [{w for w in t if df[w] <= 25} for t in titles]  # rare title words
    when = [datetime.fromisoformat(n["date"]) for n in items]
    index, cluster_of, clusters = defaultdict(list), {}, []
    for i in sorted(range(len(items)), key=lambda k: when[k]):
        best, best_sim = None, 0.0
        for j in {j for w in strong[i] for j in index[w]}:
            a, b = items[i], items[j]
            if (a["lang"], a["cat"]) != (b["lang"], b["cat"]) or a["source"] == b["source"]:
                continue
            if abs((when[i] - when[j]).total_seconds()) > hours * 3600 or len(strong[i] & strong[j]) < 2:
                continue
            c = cluster_of[j]
            if len(clusters[c]) >= max_size or any(items[m]["source"] == a["source"] for m in clusters[c]):
                continue
            sim = sum(x * vec[j].get(w, 0.0) for w, x in vec[i].items())
            if sim >= threshold and sim > best_sim:
                best, best_sim = c, sim
        if best is None:
            best = len(clusters)
            clusters.append([])
        clusters[best].append(i)
        cluster_of[i] = best
        for w in strong[i]:
            index[w].append(i)
    for k, members in enumerate(clusters):
        if len(members) > 1:
            lead = min(members, key=lambda m: (items[m]["source"] not in official, not items[m].get("summary"), when[m]))
            for m in members:
                items[m]["group"] = f"g{k}"
            items[lead]["lead"] = True
    return items
