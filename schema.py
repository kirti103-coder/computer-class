from typing import Dict

def student_helper(doc: Dict) -> Dict:
    """
    Convert a MongoDB document (with _id and possibly ObjectId file ids)
    into a JSON-serializable dict. This function is intentionally placed
    in schema.py as requested.
    """
    if not doc:
        return {}

    # convert _id to id string
    doc["id"] = str(doc.get("_id"))
    # remove original _id to avoid ObjectId serialization issues
    doc.pop("_id", None)

    # convert GridFS file ids if present
    if doc.get("marksheet_file_id"):
        doc["marksheet_file_id"] = str(doc["marksheet_file_id"])
    if doc.get("idproof_file_id"):
        doc["idproof_file_id"] = str(doc["idproof_file_id"])

    return doc