import pytest

from app.adapters.discovery import validate_private_ipv4, validate_private_subnet
from app.adapters.samsung_sdb import (
    extract_wgt_package_id,
    parse_applist_output,
    validate_package_id,
    validate_sdb_app_id,
)

SAMPLE_APPLIST = """\
\tApplication List for user 5001\r
\tUser's Application \r
\t Name \t AppID \r
\t=================================================\r
\t'Photo player'\t 'org.tizen.mycontent-photo-player-tv'\r
\t'Spotify - Music and Podcasts'\t 'rJeHak5zRg.Spotify'\r
\t'DisneyPlusPreviewService'\t 'MCmYXNxgcu.DisneyPlusService'\r
\t'YouTube'\t '9Ur5IzDKqV.TizenYouTube'\r
\t''\t 'org.tizen.tts-engine-vd-noti'\r
\t'Internet'\t 'org.tizen.browser'\r
\t'Plex'\t 'kIciSQlYEM.plex'\r
"""


def test_parse_applist_distinguishes_user_and_system_apps():
    parsed = parse_applist_output(SAMPLE_APPLIST)
    by_id = {a["sdb_app_id"]: a for a in parsed}

    assert by_id["rJeHak5zRg.Spotify"]["is_system"] is False
    assert by_id["9Ur5IzDKqV.TizenYouTube"]["is_system"] is False
    assert by_id["kIciSQlYEM.plex"]["is_system"] is False
    assert by_id["org.tizen.browser"]["is_system"] is False

    assert by_id["org.tizen.mycontent-photo-player-tv"]["is_system"] is True
    assert by_id["MCmYXNxgcu.DisneyPlusService"]["is_system"] is True
    assert by_id["org.tizen.tts-engine-vd-noti"]["is_system"] is True


def test_validate_sdb_app_id_rejects_shell_injection():
    assert validate_sdb_app_id("9Ur5IzDKqV.TizenYouTube") == "9Ur5IzDKqV.TizenYouTube"
    with pytest.raises(ValueError):
        validate_sdb_app_id("9Ur5IzDKqV.TizenYouTube; rm -rf /")
    with pytest.raises(ValueError):
        validate_sdb_app_id("$(whoami)")


def test_validate_private_network_boundaries():
    assert validate_private_ipv4("192.168.1.14") == "192.168.1.14"
    with pytest.raises(ValueError):
        validate_private_ipv4("8.8.8.8")

    net = validate_private_subnet("192.168.1.0/24")
    assert str(net) == "192.168.1.0/24"
    with pytest.raises(ValueError):
        validate_private_subnet("10.0.0.0/8")
    with pytest.raises(ValueError):
        validate_private_subnet("1.1.1.0/24")


def test_wgt_package_id_extraction_and_protection():
    assert extract_wgt_package_id("9Ur5IzDKqV.TizenYouTube") == "9Ur5IzDKqV"
    assert extract_wgt_package_id("WzRWFxovpO.MMSTizenWebApp") == "WzRWFxovpO"
    assert extract_wgt_package_id("org.tizen.browser") is None
    assert extract_wgt_package_id("org.tizen.netflix-app") is None
    assert extract_wgt_package_id("jLU2jKvbyN.PrivacyChoices") is None
    assert extract_wgt_package_id("RN1MCdNq8t.Netflix") is None

    assert validate_package_id("4ovn894vo9") == "4ovn894vo9"
    with pytest.raises(ValueError):
        validate_package_id("org.tizen.browser")
    with pytest.raises(ValueError):
        validate_package_id("jLU2jKvbyN")
    with pytest.raises(ValueError):
        validate_package_id("4ovn894vo9;id")
