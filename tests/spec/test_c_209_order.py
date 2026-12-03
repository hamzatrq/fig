"""C-209: natural order of items under a journey."""

ADMIN_SCREENS = """# admin: screens

## S-2  Admin overview
Serves: J-1

Shows the orders waiting for review. The page lists them newest first.

## E-5  The overview lists waiting orders
Checks: S-2

Given two orders waiting for review
When the admin opens the overview
Then the page lists both orders
"""


def test_e293_items_under_journey_in_natural_order_across_files(board, sample_files):
    """E-293: items under a journey are in natural order across files."""
    api = board()
    files = dict(sample_files)
    files["modules/admin/screens.md"] = ADMIN_SCREENS
    assert api.publish(files=files).status_code == 200
    s = api.status()
    j1 = next(j for j in s["journeys"] if j["id"] == "J-1")
    assert [i["id"] for i in j1["items"]] == ["C-1", "S-1", "S-2"]
