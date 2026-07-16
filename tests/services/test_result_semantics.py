from services.result_semantics import ResultSemantics


def test_pass_semantics_do_not_depend_on_class_id():
    semantics = ResultSemantics()
    assert semantics.is_pass("双装饰线", "standar1", 0)
    assert not semantics.is_pass("双装饰线", "offset1", 1)


def test_unknown_class_is_not_guessed_as_pass():
    assert not ResultSemantics().is_pass("孔径", "unknown", 1)
