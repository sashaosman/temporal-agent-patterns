from patterns.saga import compensation_plan


def test_full_plan_runs_in_reverse():
    completed = ["create_draft", "publish", "announce"]
    assert compensation_plan(completed) == [
        "retract_announcement",
        "retract_publish",
        "delete_draft",
    ]


def test_partial_progress_only_compensates_what_ran():
    assert compensation_plan(["create_draft", "publish"]) == [
        "retract_publish",
        "delete_draft",
    ]


def test_steps_with_nothing_to_undo_are_skipped():
    assert compensation_plan(["gather_sources", "create_draft"]) == ["delete_draft"]


def test_nothing_completed_nothing_to_do():
    assert compensation_plan([]) == []
