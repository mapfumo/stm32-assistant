from src.engine.lesson_engine import LessonEngine


def test_lessons_are_listed_and_loadable():
    engine = LessonEngine()
    lessons = engine.list_lessons()
    assert lessons
    lesson = engine.get_lesson(lessons[0]["key"])
    assert lesson is not None
    assert lesson["section_count"] == len(lesson["sections"])


def test_lesson_detection_requires_learning_intent():
    engine = LessonEngine()
    assert engine.detect_lesson("teach me GPIO") == "gpio"
    assert engine.detect_lesson("GPIO output is not working") is None


def test_unknown_lesson_returns_none():
    assert LessonEngine().get_lesson("not-a-lesson") is None
