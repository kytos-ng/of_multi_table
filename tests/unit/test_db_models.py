"""Tests for DB models"""

import pytest
from db.models import PipelineBaseDoc
from pydantic import ValidationError


class TestDBModels:
    """Test the DB models"""

    def setup_method(self):
        """Execute steps before each test"""
        self.pipeline = {
            "multi_table": [
                {
                    "table_id": 0,
                    "description": "Table for testing",
                    "table_miss_flow": {
                        "priority": 0,
                        "match": {},
                        "instructions": [
                            {"instruction_type": "goto_table", "table_id": 1}
                        ],
                    },
                    "napps_table_groups": {"of_lldp": ["base"]},
                }
            ]
        }

    def test_pipelinebasedoc(self):
        """Test PipelineBaseDoc"""
        pipeline = PipelineBaseDoc(**self.pipeline)
        multi_table = pipeline.multi_table[0]
        table_miss_flow = multi_table.table_miss_flow
        assert pipeline.status == "disabled"
        assert multi_table.table_id == 0
        assert multi_table.description == "Table for testing"
        assert multi_table.napps_table_groups["of_lldp"] == ["base"]
        assert table_miss_flow.priority == 0
        assert len(table_miss_flow.instructions) == 1

    def test_validate_table_group(self):
        """Test validate table group"""
        pipeline = {
            "multi_table": [
                {
                    "table_id": 0,
                    "table_miss_flow": {
                        "priority": 0,
                        "instructions": [
                            {"instruction_type": "goto_table", "table_id": 1}
                        ],
                    },
                },
                {
                    "table_id": 1,
                    "table_miss_flow": {
                        "priority": 0,
                        "instructions": [
                            {"instruction_type": "goto_table", "table_id": 1}
                        ],
                    },
                },
            ]
        }
        with pytest.raises(ValidationError):
            PipelineBaseDoc(**pipeline)

    def test_validate_intructions(self):
        """Test validate instructions"""
        pipeline = {
            "multi_table": [
                {"table_id": 0, "napps_table_groups": {"mef_eline": ["epl"]}},
                {"table_id": 1, "napps_table_groups": {"mef_eline": ["evpl", "epl"]}},
            ]
        }
        with pytest.raises(ValidationError):
            PipelineBaseDoc(**pipeline)

    def test_validate_table_id(self):
        """Test validate table id"""
        pipeline = {"multi_table": [{"table_id": 1}, {"table_id": 1}]}
        with pytest.raises(ValidationError):
            PipelineBaseDoc(**pipeline)

    @pytest.mark.parametrize(
        "tables, message",
        [
            ([(0, {"mef_eline": ["epl"], "telemetry_int": ["epl"]})], "above 0"),
            ([(2, {"telemetry_int": ["evpl"]})], "mef_eline"),
            (
                [(1, {"mef_eline": ["epl"]}), (2, {"telemetry_int": ["epl"]})],
                "mef_eline",
            ),
            (
                [
                    (3, {"telemetry_int": ["epl", "evpl"]}),
                    (0, {"mef_eline": ["epl"]}),
                    (1, {"mef_eline": ["evpl"]}),
                ],
                "mef_eline",
            ),
        ],
    )
    def test_telemetry_table_conflicts(self, tables, message):
        """Reject missing, misplaced, and overlapping table groups."""
        pipeline = [
            {"table_id": table_id, "napps_table_groups": groups}
            for table_id, groups in tables
        ]
        with pytest.raises(ValidationError, match=message):
            PipelineBaseDoc(multi_table=pipeline)

    def test_telemetry_tables_out_of_order(self):
        """Compare table IDs rather than the order of the input."""
        PipelineBaseDoc(
            multi_table=[
                {"table_id": 3, "napps_table_groups": {"telemetry_int": ["epl"]}},
                {"table_id": 2, "napps_table_groups": {"telemetry_int": ["evpl"]}},
                {"table_id": 0, "napps_table_groups": {"mef_eline": ["epl", "evpl"]}},
            ]
        )

    def test_mef_eline_without_telemetry_groups(self):
        """An empty telemetry group list should not restrict mef_eline."""
        PipelineBaseDoc(
            multi_table=[
                {"table_id": 0, "napps_table_groups": {"telemetry_int": []}},
                {"table_id": 2, "napps_table_groups": {"mef_eline": ["evpl"]}},
            ]
        )
