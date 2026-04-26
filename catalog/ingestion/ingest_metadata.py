from __future__ import annotations

import os

from databuilder.extractor.postgres_metadata_extractor import PostgresMetadataExtractor
from databuilder.job.job import DefaultJob
from databuilder.loader.file_system_csv_loader import FsCsvLoader
from databuilder.publisher.neo4j_csv_publisher import Neo4jCsvPublisher
from databuilder.task.task import DefaultTask


def run_ingestion() -> None:
    conn = os.getenv("DGQS_DATABASE_URL", "postgresql://governance:governance@localhost:5432/governance")
    job_config = {
        "extractor.postgres_metadata.{}".format(PostgresMetadataExtractor.CONN_STRING): conn,
        "extractor.postgres_metadata.{}".format(PostgresMetadataExtractor.SCHEMA_FILTER): "analytics",
        "extractor.postgres_metadata.{}".format(PostgresMetadataExtractor.CLUSTER_KEY): "gold",
        "extractor.postgres_metadata.{}".format(PostgresMetadataExtractor.DATABASE_KEY): "analytics",
        "loader.filesystem_csv.{}".format(FsCsvLoader.FS_ROOT): "/tmp/amundsen_metadata",
        "publisher.neo4j.{}".format(Neo4jCsvPublisher.NODE_FILES_DIR): "/tmp/amundsen_metadata",
        "publisher.neo4j.{}".format(Neo4jCsvPublisher.RELATION_FILES_DIR): "/tmp/amundsen_metadata",
        "publisher.neo4j.{}".format(Neo4jCsvPublisher.NEO4J_END_POINT_KEY): "bolt://localhost:7687",
        "publisher.neo4j.{}".format(Neo4jCsvPublisher.NEO4J_USER): "neo4j",
        "publisher.neo4j.{}".format(Neo4jCsvPublisher.NEO4J_PASSWORD): "test",
    }

    task = DefaultTask(
        extractor=PostgresMetadataExtractor(),
        loader=FsCsvLoader(),
        publisher=Neo4jCsvPublisher(),
    )
    job = DefaultJob(conf=job_config, task=task)
    job.launch()


if __name__ == "__main__":
    run_ingestion()
