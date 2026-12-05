from app.graph.nodes.review import _evaluate

BASE = {
    "sub_topics": [{"id": "t1", "title": "Solar homes"}],
    "research_results": {
        "t1": {
            "content": "- Three women installed 45 solar home systems in Humla in one month [1]\n"
            "- Switching to solar lighting cuts kerosene smoke by at least 99% [1]"
        }
    },
}

GOOD = (
    "# Solar in Humla\n\nIn Humla, three women installed 45 solar home systems in a month [1]. "
    "The switch cuts kerosene smoke by at least 99% [1]."
)
BAD = (
    "# Solar\n\nThe sources say 45 systems were installed, though another source confirms 450 [1]. "
    "Solar has made Nepal the world's leader in rural electrification and doubled all farmers' "
    "incomes [1]. Solar is great. Solar is great."
)

for name, body in (("GOOD", GOOD), ("BAD", BAD)):
    verdict = _evaluate({**BASE, "draft_body": body})
    print(name, verdict.score, verdict.issues)