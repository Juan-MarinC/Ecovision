import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, text

from ecovision.modules.detection.domain.model import AnalysisResult
from ecovision.shared.kernel import new_id


class SqlAnalysisRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def has_analysis(self, media_id: UUID) -> bool:
        return bool(
            self._conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM detection.image_analyses WHERE media_id = :m)"),
                {"m": media_id},
            ).scalar_one()
        )

    def add_completed(
        self, analysis_id: UUID, media_id: UUID, result: AnalysisResult, at: datetime
    ) -> None:
        self._conn.execute(
            text("""INSERT INTO detection.image_analyses
                      (id, media_id, status, model_name, model_version, dataset_version, quality,
                       summary, completed_at)
                    VALUES (:id, :m, 'COMPLETED', :name, :version, :dataset,
                            CAST(:quality AS jsonb), CAST(:summary AS jsonb), :at)"""),
            {
                "id": analysis_id,
                "m": media_id,
                "name": result.model_name,
                "version": result.model_version,
                "dataset": result.dataset_version,
                "quality": json.dumps(dict(result.quality)),
                "summary": json.dumps(dict(result.summary)) if result.summary else None,
                "at": at,
            },
        )
        if result.detections:
            self._conn.execute(
                text("""INSERT INTO detection.detections
                          (id, analysis_id, label, confidence, bbox_x, bbox_y, bbox_w, bbox_h)
                        VALUES (:id, :a, :label, :conf, :x, :y, :w, :h)"""),
                [
                    {
                        "id": new_id(),
                        "a": analysis_id,
                        "label": d.label,
                        "conf": d.confidence,
                        "x": d.bbox[0],
                        "y": d.bbox[1],
                        "w": d.bbox[2],
                        "h": d.bbox[3],
                    }
                    for d in result.detections
                ],
            )

    def add_failed(self, analysis_id: UUID, media_id: UUID, error_code: str, at: datetime) -> None:
        self._conn.execute(
            text("""INSERT INTO detection.image_analyses (id, media_id, status, error_code,
                                                          completed_at)
                    VALUES (:id, :m, 'FAILED', :code, :at)"""),
            {"id": analysis_id, "m": media_id, "code": error_code, "at": at},
        )

    def latest_for(self, media_ids: Sequence[UUID]) -> dict[UUID, dict[str, Any]]:
        """El análisis más reciente de cada foto, listo para mostrarse en el panel."""
        if not media_ids:
            return {}
        rows = self._conn.execute(
            text("""SELECT DISTINCT ON (a.media_id) a.media_id, a.status, a.model_name,
                           a.model_version, a.quality, a.summary, a.error_code, a.completed_at,
                           COALESCE((SELECT json_agg(json_build_object(
                                       'label', d.label, 'confidence', d.confidence,
                                       'bbox', json_build_array(d.bbox_x, d.bbox_y,
                                                                d.bbox_w, d.bbox_h))
                                       ORDER BY d.confidence DESC)
                                     FROM detection.detections d WHERE d.analysis_id = a.id),
                                    '[]') AS detections
                    FROM detection.image_analyses a
                    WHERE a.media_id = ANY(:ids)
                    ORDER BY a.media_id, a.completed_at DESC"""),
            {"ids": list(media_ids)},
        ).all()
        return {
            r.media_id: {
                "status": r.status,
                "model": f"{r.model_name} {r.model_version}" if r.model_name else None,
                "quality": r.quality,
                "detections": r.detections,
                "summary": r.summary,
                "error_code": r.error_code,
                "completed_at": r.completed_at,
            }
            for r in rows
        }
