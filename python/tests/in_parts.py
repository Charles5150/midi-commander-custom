"""One long test over a list, made into several, so pytest -n runs them side by side.

    def every_template(self, templates):
        for t in templates: ...

    in_parts(MyTest, "test_every_template", every_template, TEMPLATES)

gives MyTest test_every_template_1 to _4, each with every fourth item.
"""

PARTS = 4


def in_parts(cls, name, body, items, parts=PARTS):
    items = list(items)
    for k in range(parts):
        def test(self, k=k):
            body(self, items[k::parts])
        test.__name__ = f"{name}_{k + 1}"
        test.__doc__ = body.__doc__
        setattr(cls, test.__name__, test)
