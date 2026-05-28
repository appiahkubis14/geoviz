"""Tests for geoviz CLI commands."""

from __future__ import annotations

from pathlib import Path


class TestCliVersion:
    def test_version_flag(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "1.0.0" in result.output

    def test_help_flag(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "geoviz" in result.output.lower()


class TestCliView:
    def test_view_geojson(self, cli_runner, points_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "out.html")
        result = cli_runner.invoke(main, ["view", str(points_geojson), "-o", out])
        assert result.exit_code == 0
        assert Path(out).exists()

    def test_view_missing_file(self, cli_runner, tmp_path):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["view", str(tmp_path / "nope.geojson")])
        assert result.exit_code != 0

    def test_view_with_color(self, cli_runner, polygons_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "out.html")
        result = cli_runner.invoke(main, [
            "view", str(polygons_geojson), "-o", out, "--color", "#ff0000"
        ])
        assert result.exit_code == 0

    def test_view_help(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["view", "--help"])
        assert result.exit_code == 0
        assert "SOURCE" in result.output

    def test_view_pmtiles(self, cli_runner, sample_pmtiles, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "pm.html")
        result = cli_runner.invoke(main, ["view", str(sample_pmtiles), "-o", out])
        assert result.exit_code == 0

    def test_view_with_zoom(self, cli_runner, points_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "zoom.html")
        result = cli_runner.invoke(main, [
            "view", str(points_geojson), "-o", out, "--zoom", "8"
        ])
        assert result.exit_code == 0


class TestCliProfile:
    def test_profile_prints_output(self, cli_runner, points_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["profile", str(points_geojson)])
        assert result.exit_code == 0
        assert "format" in result.output.lower() or "geojson" in result.output.lower()

    def test_profile_json_output(self, cli_runner, points_geojson):
        import json
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["profile", str(points_geojson), "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "format" in data

    def test_profile_help(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["profile", "--help"])
        assert result.exit_code == 0


class TestCliInfo:
    def test_info_command(self, cli_runner, points_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["info", str(points_geojson)])
        assert result.exit_code == 0

    def test_info_json_output(self, cli_runner, points_geojson):
        import json
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["info", str(points_geojson), "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "name" in data


class TestCliStats:
    def test_stats_command(self, cli_runner, points_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["stats", str(points_geojson)])
        assert result.exit_code == 0
        assert "Features" in result.output or "100" in result.output

    def test_stats_polygons(self, cli_runner, polygons_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["stats", str(polygons_geojson)])
        assert result.exit_code == 0


class TestCliValidate:
    def test_validate_valid_file(self, cli_runner, points_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["validate", str(points_geojson)])
        assert result.exit_code == 0
        assert "valid" in result.output.lower()

    def test_validate_help(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["validate", "--help"])
        assert result.exit_code == 0


class TestCliSchema:
    def test_schema_command(self, cli_runner, points_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["schema", str(points_geojson)])
        assert result.exit_code == 0
        assert "id" in result.output or "name" in result.output

    def test_schema_shows_geometry(self, cli_runner, polygons_geojson):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["schema", str(polygons_geojson)])
        assert result.exit_code == 0


class TestCliConvert:
    def test_convert_geojson_to_gpkg(self, cli_runner, points_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "out.gpkg")
        result = cli_runner.invoke(main, ["convert", str(points_geojson), out])
        assert result.exit_code == 0
        assert Path(out).exists()

    def test_convert_geojson_to_csv(self, cli_runner, points_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "out.csv")
        result = cli_runner.invoke(main, ["convert", str(points_geojson), out])
        assert result.exit_code == 0
        assert Path(out).exists()

    def test_convert_help(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["convert", "--help"])
        assert result.exit_code == 0


class TestCliMerge:
    def test_merge_two_files(self, cli_runner, points_geojson, polygons_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "merged.geojson")
        result = cli_runner.invoke(main, [
            "merge", str(points_geojson), str(polygons_geojson), "-o", out
        ])
        assert result.exit_code == 0
        assert Path(out).exists()


class TestCliFormats:
    def test_formats_command(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["formats"])
        assert result.exit_code == 0
        assert ".geojson" in result.output
        assert ".tif" in result.output


class TestCliConfig:
    def test_config_show(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["config", "--show"])
        assert result.exit_code == 0
        assert "theme" in result.output


class TestCliCache:
    def test_cache_info(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["cache", "--info"])
        assert result.exit_code == 0

    def test_cache_clear(self, cli_runner):
        from geoviz.cli import main
        result = cli_runner.invoke(main, ["cache", "--clear"])
        assert result.exit_code == 0


class TestCliAnimate:
    def test_animate_two_files(self, cli_runner, points_geojson, polygons_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "anim.html")
        result = cli_runner.invoke(main, [
            "animate", str(points_geojson), str(polygons_geojson), "-o", out
        ])
        assert result.exit_code == 0
        assert Path(out).exists()


class TestCliCompare:
    def test_compare_two_files(self, cli_runner, points_geojson, polygons_geojson, tmp_path):
        from geoviz.cli import main
        out = str(tmp_path / "compare.html")
        result = cli_runner.invoke(main, [
            "compare", str(points_geojson), str(polygons_geojson), "-o", out
        ])
        assert result.exit_code == 0
        assert Path(out).exists()
