from services.record_filters import RecordFilters
from services.record_service import RecordService


def _seed(temp_db):
    user = temp_db.execute(
        "INSERT INTO users(username,password_hash,role,display_name) VALUES(?,?,?,?)",
        ("worker", "hash", "worker", "Worker"),
    ).lastrowid
    for vehicle, class_id in (("520m", 0), ("520m", 1), ("other", 0)):
        temp_db.execute(
            """INSERT INTO detection_records
            (vehicle,content,workstation,image_path,class_id,class_name,label_text,
             confidence,inference_time_ms,batch_number,operator_id)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (vehicle, "双装饰线", "3号", "a.jpg", class_id, "offset1", "NG", .9, 10, "B1", user),
        )
    temp_db.commit()


def test_page_total_and_export_share_filters(temp_db):
    _seed(temp_db)
    service = RecordService(temp_db)
    filters = RecordFilters(vehicle="520m", class_id=0)
    page = service.query_page(filters, page=1, page_size=20)
    rows = service.query_for_export(filters)
    assert page.total == len(rows) == 1


def test_record_filters_include_workstation_in_count(temp_db):
    _seed(temp_db)
    service = RecordService(temp_db)
    page = service.query_page(RecordFilters(workstation="3号"), page=1, page_size=2)
    assert page.total == 3
    assert len(page.items) == 2
