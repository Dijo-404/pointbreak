from pointbreak.families.pipenet.answer import answer, graph_from_scene
from pointbreak.families.pipenet.schema import Scene


def test_basic_scene_answer(load_scene):
    scene = load_scene("scene_basic")
    Scene.model_validate(scene)
    assert answer(scene, "") == ["F1", "F3"]


def test_overpass_connects_only_at_endpoints(load_scene):
    scene = load_scene("scene_overpass")
    Scene.model_validate(scene)
    graph = graph_from_scene(scene)
    assert graph.has_edge("n6", "n3")
    assert not graph.has_edge("n2", "n6")
    assert answer(scene, "") == ["F1", "F3"]


def test_overpass_matters(load_scene):
    scene = load_scene("scene_overpass")
    scene["overpasses"] = []
    assert answer(scene, "") == ["F1"]
