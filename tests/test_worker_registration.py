from patterns.worker import CORE_WORKFLOWS, all_workflows, load_example_workflows


def test_example_workflows_load():
    names = {cls.__name__ for cls in load_example_workflows()}
    assert names == {
        "ApprovalWaitContinueAsNew",
        "FanOutResearchWithApproval",
        "FanOutPlainWithApproval",
        "ResearchWithApprovalDeadline",
        "ResearchWithModelHeartbeat",
        "ResearchWithRetries",
        "PublishSagaWithApproval",
    }


def test_all_workflows_includes_core_and_examples_without_dupes():
    workflows = all_workflows()
    assert all(cls in workflows for cls in CORE_WORKFLOWS)
    assert len(workflows) == len({id(cls) for cls in workflows})
    assert len(workflows) == len(CORE_WORKFLOWS) + 7
