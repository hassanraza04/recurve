from recurve.orchestration import defs


def test_metrics_build_after_the_import() -> None:
    graph = defs.resolve_asset_graph()
    keys = {key.to_user_string() for key in graph.get_all_asset_keys()}
    assert keys == {"raw_billing", "metrics"}
