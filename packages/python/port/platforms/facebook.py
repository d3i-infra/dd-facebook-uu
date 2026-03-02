"""
Facebook

This module contains extraction logic for Facebook data donation studies.

Supports DDPs in the English language in both JSON and HTML file formats.
"""

import logging
import re
import zipfile
from datetime import datetime
from pathlib import Path

import pandas as pd

import port.api.props as props
import port.api.d3i_props as d3i_props
import port.helpers.extraction_helpers as eh
import port.helpers.validate as validate
from port.platforms.flow_builder import FlowBuilder

from port.helpers.validate import (
    DDPCategory,
    DDPFiletype,
    Language,
)

logger = logging.getLogger(__name__)

DDP_CATEGORIES = [
    DDPCategory(
        id="json_en",
        ddp_filetype=DDPFiletype.JSON,
        language=Language.EN,
        known_files=[
"subscription_for_no_ads.json", "other_categories_used_to_reach_you.json", "ads_feedback_activity.json", "ads_personalization_consent.json", "advertisers_you've_interacted_with.json", "advertisers_using_your_activity_or_information.json", "story_views_in_past_7_days.json", "ad_preferences.json", "groups_you've_searched_for.json", "your_search_history.json", "primary_public_location.json", "timezone.json", "primary_location.json", "your_privacy_jurisdiction.json", "people_and_friends.json", "ads_interests.json", "notifications.json", "notification_of_meta_privacy_policy_update.json", "recently_viewed.json", "recently_visited.json", "your_avatar.json", "meta_avatars_post_backgrounds.json", "contacts_sync_settings.json", "timezone.json", "autofill_information.json", "profile_information.json", "profile_update_history.json", "your_transaction_survey_information.json", "your_recently_followed_history.json", "your_recently_used_emojis.json", "no-data.txt", "navigation_bar_activity.json", "pages_and_profiles_you_follow.json", "pages_you've_liked.json", "your_saved_items.json", "fundraiser_posts_you_likely_viewed.json", "your_fundraiser_donations_information.json", "your_event_responses.json", "event_invitations.json", "your_event_invitation_links.json", "likes_and_reactions_1.json", "your_uncategorized_photos.json", "payment_history.json", "no-data.txt", "your_answers_to_membership_questions.json", "your_group_membership_activity.json", "your_contributions.json", "group_posts_and_comments.json", "your_comments_in_groups.json", "instant_games.json", "your_page_or_groups_badges.json", "instant_games_usage_data.json", "no-data.txt", "who_you've_followed.json", "people_you_may_know.json", "received_friend_requests.json", "your_friends.json", "who_you've_followed.json",
        ],
    ),
    DDPCategory(
        id="html_en",
        ddp_filetype=DDPFiletype.HTML,
        language=Language.EN,
        known_files=[
            "index.html",
            "profile_information.html",
            "timeline.html",
            "likes_and_reactions_1.html",
            "recently_viewed.html",
            "recently_visited.html",
            "your_search_history.html",
            "your_friends.html",
            "notifications.html",
            "ads_interests.html",
            "your_group_membership_activity.html",
            "pages_and_profiles_you_follow.html",
            "your_posts_and_stories.html",
            "profile_update_history.html",
        ],
    ),
]

# Regex to identify the start of a Facebook HTML export timestamp.
# Matches "Dec 30, 2023", "December 30, 2023", "30 Dec 2023", etc.
_TIMESTAMP_RE = re.compile(
    r"^(?:"
    r"[A-Z][a-z]{1,8}\.?\s+\d{1,2},?\s+\d{4}"  # "Dec 30, 2023" / "December 30, 2023"
    r"|\d{1,2}\s+[A-Z][a-z]{1,8}\.?\s+\d{4}"    # "30 Dec 2023"
    r")"
)


def _parse_facebook_html_timestamp(text: str) -> str:
    """Convert a Facebook HTML export timestamp string to ISO 8601 format."""
    # Strip trailing timezone indicators like "UTC+1", "UTC-5", bare "UTC"
    text = re.sub(r"\s+UTC[+-]?\d*\s*$", "", text.strip())

    formats = [
        "%b %d, %Y, %I:%M %p",    # "Dec 30, 2023, 12:11 PM"
        "%B %d, %Y, %I:%M %p",    # "December 30, 2023, 12:11 PM"
        "%b %d, %Y at %I:%M %p",  # "Dec 30, 2023 at 12:11 PM"
        "%B %d, %Y at %I:%M %p",  # "December 30, 2023 at 12:11 PM"
        "%b %d, %Y",              # "Dec 30, 2023"
        "%B %d, %Y",              # "December 30, 2023"
        "%d %b %Y at %I:%M %p",  # "30 Dec 2023 at 12:11 PM"
        "%d %B %Y at %I:%M %p",  # "30 December 2023 at 12:11 PM"
        "%d %b %Y",              # "30 Dec 2023"
        "%d %B %Y",              # "30 December 2023"
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(text, fmt)
            return dt.isoformat()
        except ValueError:
            continue

    logger.debug("Could not parse Facebook HTML timestamp: %s", text)
    return text


# ── JSON extraction functions ────────────────────────────────────────────────

def who_youve_followed_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "who_you've_followed.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["following_v3"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("name", "")),
                eh.epoch_to_iso(item.get("timestamp", {}))
            ))

        out = pd.DataFrame(datapoints, columns=["Name", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def news_your_locations_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "facebook_news/your_locations.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["news_your_locations_v2"]  # pyright: ignore
        for item in items:
            datapoints.append(
                item
            )
        out = pd.DataFrame(datapoints, columns=["Location"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def notifications_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "notifications/notifications.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["notifications_v2"]  # pyright: ignore
        for item in items:
            denested_dict = eh.dict_denester(item)
            datapoints.append((
                eh.find_item(denested_dict, "text"),
                eh.find_item(denested_dict, "href"),
                eh.find_item(denested_dict, "unread"),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Text", "Link", "Gelezen", "Datum"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def content_sharing_you_have_created_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "content_sharing_links_you_have_created.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        for item in d:
            denested_dict = eh.dict_denester(item)
            datapoints.append((
                eh.find_item(denested_dict, "href"),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Link", "Datum en Tijd"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def facebook_reels_usage_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "facebook_reels_usage_information.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d.get("label_values", []) #pyright: ignore
        d = items[0]
        for item in d["dict"]:
            denested_dict = eh.dict_denester(item)
            datapoints.append((
                eh.find_item(denested_dict, "label"),
                eh.find_item(denested_dict, "value"),
            ))

        out = pd.DataFrame(datapoints, columns=["Interactie met reels", "Waarde"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def last_28_days_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_facebook_watch_activity_in_the_last_28_days.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        denested_dict = eh.dict_denester(d)
        datapoints.append((
            eh.find_item(denested_dict, "-value"),
        ))

        out = pd.DataFrame(datapoints, columns=["Aantal"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_search_history_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_search_history.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["searches_v2"]  # pyright: ignore
        for item in items:
            denested_dict = eh.dict_denester(item)

            datapoints.append((
                eh.fix_latin1_string(eh.find_item(denested_dict, "text")),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Zoekterm", "Datum"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_friends_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_friends.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["friends_v2"]  # pyright: ignore
        datapoints.append((len(items)))

        out = pd.DataFrame(datapoints, columns=["Aantal vrienden op facebook"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def ads_interests_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "ads_interests.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["topics_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item),
            ))
        out = pd.DataFrame(datapoints, columns=["Ad"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def recently_viewed_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "recently_viewed.json")
    d = eh.read_json_from_bytes(b)
    out = pd.DataFrame()
    datapoints = []
    try:
        items = d["recently_viewed"]  # pyright: ignore
        for item in items:
            # Skip Marketplace Interactions
            if item.get("name", "") == "Marketplace Interactions":
                continue

            if "entries" in item:
                for entry in item["entries"]:
                    watch_time = entry.get("data", {}).get("watch_time", "")
                    datapoints.append((
                        eh.fix_latin1_string(item.get("name", "")),
                        eh.fix_latin1_string(entry.get("data", {}).get("name", "")),
                        entry.get("data", {}).get("uri", ""),
                        eh.epoch_to_iso(entry.get("timestamp", "")),
                        watch_time
                    ))

            if "children" in item:
                for child in item["children"]:
                    if "Marketplace" in child.get("name", ""):
                        continue
                    for entry in child["entries"]:
                        watch_time = entry.get("data", {}).get("watch_time", "")
                        if not watch_time:
                            watch_time = entry.get("data", {}).get("watch_position_seconds", "")
                        datapoints.append((
                            eh.fix_latin1_string(child.get("name", "")),
                            eh.fix_latin1_string(entry.get("data", {}).get("name", "")),
                            entry.get("data", {}).get("uri", ""),
                            eh.epoch_to_iso(entry.get("timestamp", "")),
                            watch_time
                        ))

        out = pd.DataFrame(datapoints, columns=["Watched", "Name", "Link", "Date", "Watch Time (seconds)"])  # pyright: ignore
    except Exception as e:
        logger.error("Exception caught: %s", e)
    return out


def recently_visited_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "recently_visited.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["visited_things_v2"]  # pyright: ignore
        for item in items:
            if "entries" in item:
                for entry in item["entries"]:
                    datapoints.append((
                        item.get("name", ""),
                        eh.fix_latin1_string(entry.get("data", {}).get("name", "")),
                        entry.get("data", {}).get("uri", ""),
                        eh.epoch_to_iso(entry.get("timestamp", ""))
                    ))

        out = pd.DataFrame(datapoints, columns=["Watched", "Name", "Link", "Date"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def profile_update_history_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "profile_update_history.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["profile_updates_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("title", "")),
                eh.epoch_to_iso(item.get("timestamp", ""))
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)
    return out


def your_event_responses_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_event_responses.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["event_responses_v2"]["events_joined"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("name", "")),
                eh.epoch_to_iso(item.get("start_timestamp", ""))
            ))

        out = pd.DataFrame(datapoints, columns=["Name", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def group_posts_and_comments_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "group_posts_and_comments.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        l = d["group_posts_v2"]  # pyright: ignore
        for item in l:
            denested_dict = eh.dict_denester(item)

            datapoints.append((
                eh.fix_latin1_string(eh.find_item(denested_dict, "title")),
                eh.fix_latin1_string(eh.find_item(denested_dict, "post")),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
                eh.find_item(denested_dict, "url"),
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Post", "Date", "Url"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_answers_to_membership_questions_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_answers_to_membership_questions.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["group_membership_questions_answers_v2"]["group_answers"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("group_name", "")),
            ))
        out = pd.DataFrame(datapoints, columns=["Group name"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_comments_in_groups_to_df(facebook_zip: str) -> pd.DataFrame:

    b = eh.extract_file_from_zip(facebook_zip, "your_comments_in_groups.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        l = d["group_comments_v2"]  # pyright: ignore
        for item in l:
            denested_dict = eh.dict_denester(item)

            datapoints.append((
                eh.fix_latin1_string(eh.find_item(denested_dict, "title")),
                eh.fix_latin1_string(eh.find_item(denested_dict, "comment-comment")),
                eh.fix_latin1_string(eh.find_item(denested_dict, "group")),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Comment", "Group", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_group_membership_activity_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "your_group_membership_activity.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["groups_joined_v2"]  # pyright: ignore
        for item in items:
            denested_dict = eh.dict_denester(item)

            datapoints.append((
                eh.fix_latin1_string(eh.find_item(denested_dict, "title")),
                eh.fix_latin1_string(eh.find_item(denested_dict, "name")),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Group name", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def pages_and_profiles_you_follow_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "pages_and_profiles_you_follow.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["pages_followed_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("title", "")),
                eh.epoch_to_iso(item.get("timestamp", ""))
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def pages_youve_liked_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "pages_you_ve_liked.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["page_likes_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("name", "")),
                item.get("url", ""),
                eh.epoch_to_iso(item.get("timestamp", ""))
            ))

        out = pd.DataFrame(datapoints, columns=["Name", "Url", "Timestamp"]) # pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_saved_items_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "your_saved_items.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["saves_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("title", "")),
                eh.epoch_to_iso(item.get("timestamp", ""))
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def comments_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "comments.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["comments_v2"]  # pyright: ignore
        for item in items:
            denested_dict = eh.dict_denester(item)

            datapoints.append((
                eh.fix_latin1_string(eh.find_item(denested_dict, "title")),
                eh.fix_latin1_string(eh.find_item(denested_dict, "comment-comment")),
                eh.epoch_to_iso(eh.find_item(denested_dict, "timestamp")),
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Comment", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def likes_and_reactions_to_df(facebook_zip: str) -> pd.DataFrame:
    """
    Extract likes and reactions data from Facebook JSON export.
    Returns DataFrame with Timestamp, Media, Reaction, URL, and Name columns.
    """

    out = pd.DataFrame()
    datapoints = []
    i = 1

    # First file has no number suffix
    b = eh.extract_file_from_zip(facebook_zip, "likes_and_reactions.json")
    d = eh.read_json_from_bytes(b)

    if d:
        try:
            for item in d:
                timestamp = eh.epoch_to_iso(item.get("timestamp"))
                media_list = item.get("media", [])
                media = str(len(media_list)) if media_list else "0"
                reaction = None
                url = None
                name = None
                label_values = item.get("label_values", [])
                for label_item in label_values:
                    if label_item.get("label") == "Reaction":
                        reaction = eh.fix_latin1_string(label_item.get("value"))
                    elif label_item.get("label") == "URL":
                        url = label_item.get("value")
                    elif label_item.get("label") == "Name":
                        name = eh.fix_latin1_string(label_item.get("value"))
                datapoints.append((timestamp, media, reaction, url, name))

        except Exception as e:
            logger.error("Exception caught: %s", e)
            return pd.DataFrame()

    # Process numbered files
    while True:
        b = eh.extract_file_from_zip(facebook_zip, f"likes_and_reactions_{i}.json")
        d = eh.read_json_from_bytes(b)

        if not d:
            break

        try:
            for item in d:
                timestamp = eh.epoch_to_iso(item.get("timestamp"))
                media_list = item.get("media", [])
                media = str(len(media_list)) if media_list else "0"
                reaction = None
                url = None
                name = None
                label_values = item.get("label_values", [])
                for label_item in label_values:
                    if label_item.get("label") == "Reaction":
                        reaction = eh.fix_latin1_string(label_item.get("value"))
                    elif label_item.get("label") == "URL":
                        url = label_item.get("value")
                    elif label_item.get("label") == "Name":
                        name = eh.fix_latin1_string(label_item.get("value"))
                datapoints.append((timestamp, media, reaction, url, name))
            i += 1

        except Exception as e:
            logger.error("Exception caught: %s", e)
            return pd.DataFrame()

    out = pd.DataFrame(datapoints, columns=["Timestamp", "Media", "Reaction", "URL", "Name"])
    return out


def your_comment_active_days_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "your_comment_active_days.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["label_values"]  # pyright: ignore
        for item in items:
            datapoints.append((
                item.get("label", ""),
                item.get("value", ""),
            ))

        out = pd.DataFrame(datapoints, columns=["Label", "Value"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_pages_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "your_pages.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["pages_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("name", "")),
                item.get("url", ""),
                eh.epoch_to_iso(item.get("timestamp", "")),
            ))

        out = pd.DataFrame(datapoints, columns=["Name", "Url", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def story_reactions_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "story_reactions.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        items = d["stories_feedback_v2"]  # pyright: ignore
        for item in items:
            datapoints.append((
                eh.fix_latin1_string(item.get("title", "")),
            ))

        out = pd.DataFrame(datapoints, columns=["Titel"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def your_posts_check_ins_to_df(facebook_zip: str) -> pd.DataFrame:
    b = eh.extract_file_from_zip(facebook_zip, "your_posts__check_ins__photos_and_videos_1.json")
    d = eh.read_json_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        for item in d:
            datapoints.append((
                eh.fix_latin1_string(item.get("title", "")),
                eh.epoch_to_iso(item.get("timestamp", "")),
            ))

        out = pd.DataFrame(datapoints, columns=["Title", "Timestamp"]) #pyright: ignore

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def filter_likes_by_follows(likes_df: pd.DataFrame, follows_df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter likes and reactions to include those where:
    - The Name is in the follows list, OR
    - The URL contains "groups"

    Args:
        likes_df: DataFrame from likes_and_reactions_to_df()
        follows_df: DataFrame with follows data containing 'Name' column

    Returns:
        Filtered DataFrame with likes/reactions to followed accounts or group posts
    """

    if likes_df.empty or follows_df.empty:
        return pd.DataFrame()

    followed_names = set(follows_df['Name'].dropna())
    is_followed = likes_df['Name'].isin(followed_names)
    is_group = likes_df['URL'].str.contains('groups', na=False)
    filtered_df = likes_df[is_followed | is_group].copy()
    filtered_df = filtered_df.reset_index(drop=True)
    return filtered_df


# ── HTML extraction functions ────────────────────────────────────────────────

def _detect_format(facebook_zip: str) -> str:
    """
    Detect whether a Facebook zip export is in JSON or HTML format.
    Returns 'html' if HTML files outnumber JSON files, otherwise 'json'.
    """
    try:
        with zipfile.ZipFile(facebook_zip, "r") as zf:
            names = zf.namelist()
        json_count = sum(1 for f in names if f.endswith(".json"))
        html_count = sum(1 for f in names if f.endswith(".html"))
        if html_count > json_count:
            return "html"
    except Exception as e:
        logger.error("Could not detect format: %s", e)
    return "json"


def recently_viewed_html_to_df(facebook_zip: str) -> pd.DataFrame:
    """Extract recently viewed items from a Facebook HTML export zip."""
    b = eh.extract_file_from_zip(facebook_zip, "recently_viewed.html")
    items = eh.read_html_items_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        for texts in items:
            if not texts:
                continue
            timestamp_str = ""
            name_texts = []
            for t in texts:
                if _TIMESTAMP_RE.match(t):
                    timestamp_str = _parse_facebook_html_timestamp(t)
                else:
                    name_texts.append(t)
            if name_texts or timestamp_str:
                name = eh.fix_latin1_string(" ".join(name_texts))
                datapoints.append(("", name, "", timestamp_str, ""))

        out = pd.DataFrame(
            datapoints,
            columns=["Watched", "Name", "Link", "Date", "Watch Time (seconds)"],
        )
    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


def likes_and_reactions_html_to_df(facebook_zip: str) -> pd.DataFrame:
    """
    Extract likes and reactions from a Facebook HTML export zip.
    Iterates over likes_and_reactions_1.html, likes_and_reactions_2.html, etc.
    Returns DataFrame with Timestamp, Media, Reaction, URL, and Name columns.
    """
    datapoints = []
    i = 1

    while True:
        b = eh.extract_file_from_zip(facebook_zip, f"likes_and_reactions_{i}.html")
        if not b.getvalue():
            break

        items = eh.read_html_items_from_bytes(b)
        try:
            for texts in items:
                if not texts:
                    continue
                timestamp_str = ""
                content_texts = []
                for t in texts:
                    if _TIMESTAMP_RE.match(t):
                        timestamp_str = _parse_facebook_html_timestamp(t)
                    else:
                        content_texts.append(t)

                content = " ".join(content_texts)
                reaction = None
                m = re.search(r"reacted (\w+) to", content, re.IGNORECASE)
                if m:
                    reaction = m.group(1)

                if timestamp_str or content:
                    datapoints.append((timestamp_str, "0", reaction, None, None))

        except Exception as e:
            logger.error("Exception caught: %s", e)

        i += 1

    if not datapoints:
        return pd.DataFrame()

    return pd.DataFrame(
        datapoints, columns=["Timestamp", "Media", "Reaction", "URL", "Name"]
    )


def who_youve_followed_html_to_df(facebook_zip: str) -> pd.DataFrame:
    """Extract followed accounts from a Facebook HTML export zip."""
    b = eh.extract_file_from_zip(facebook_zip, "who_you've_followed.html")
    items = eh.read_html_items_from_bytes(b)

    out = pd.DataFrame()
    datapoints = []

    try:
        for texts in items:
            if not texts:
                continue
            timestamp_str = ""
            name_texts = []
            for t in texts:
                if _TIMESTAMP_RE.match(t):
                    timestamp_str = _parse_facebook_html_timestamp(t)
                else:
                    name_texts.append(t)
            if name_texts:
                name = eh.fix_latin1_string(" ".join(name_texts))
                datapoints.append((name, timestamp_str))

        out = pd.DataFrame(datapoints, columns=["Name", "Timestamp"])

    except Exception as e:
        logger.error("Exception caught: %s", e)

    return out


# ── Main extraction entry point ──────────────────────────────────────────────

def extraction(facebook_zip: str) -> list[d3i_props.PropsUIPromptConsentFormTableViz]:
    fmt = _detect_format(facebook_zip)

    if fmt == "html":
        landr = likes_and_reactions_html_to_df(facebook_zip)
        follows = who_youve_followed_html_to_df(facebook_zip)
        viewed = recently_viewed_html_to_df(facebook_zip)
    else:
        landr = likes_and_reactions_to_df(facebook_zip)
        follows = who_youve_followed_to_df(facebook_zip)
        viewed = recently_viewed_to_df(facebook_zip)

    landr_filter = filter_likes_by_follows(landr, follows)

    tables = [
        d3i_props.PropsUIPromptConsentFormTableViz(
            id="facebook_recently_viewed",
            data_frame=viewed,
            title=props.Translatable({
                "en": "Facebook items you recently viewed",
                "nl": "Facebook items die je recentelijk hebt bekeken",
            }),
            description=props.Translatable({
                "en": "This table shows the Facebook posts, videos, and other items you have recently viewed.",
                "nl": "Deze tabel toont de Facebook-posts, video's en andere items die je recentelijk hebt bekeken.",
            }),
        ),
        d3i_props.PropsUIPromptConsentFormTableViz(
            id="facebook_likes_and_reactions",
            data_frame=landr_filter,
            title=props.Translatable({
                "en": "Likes and reactions on Facebook",
                "nl": "Likes en reacties op Facebook",
            }),
            description=props.Translatable({
                "en": "This table shows your likes and reactions to posts, comments, and other content on Facebook.",
                "nl": "Deze tabel toont je likes en reacties op berichten, commentaren en andere content op Facebook.",
            }),
        ),
    ]
    return [table for table in tables if not table.data_frame.empty]


class FacebookFlow(FlowBuilder):
    def __init__(self, session_id: int):
        super().__init__(session_id, "Facebook")

    def validate_file(self, file):
        return validate.validate_zip(DDP_CATEGORIES, file)

    def extract_data(self, file_value, validation):
        return extraction(file_value)


def process(session_id):
    flow = FacebookFlow(session_id)
    return flow.start_flow()
