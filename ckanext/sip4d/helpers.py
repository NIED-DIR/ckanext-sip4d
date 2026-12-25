# encoding: utf-8

import re
import json
from datetime import datetime
from dateutil.parser import parse
from dateutil.tz import datetime_exists, datetime_ambiguous
import pytz
import ckan.plugins.toolkit as tk
from ckan.common import config
import ckan.lib.helpers as h

import ckan.logic as logic
import logging

log = logging.getLogger(__name__)


def get_sip4d_pkg_dict_extra(pkg_dict, key, default=None):
    """
    パッケージの対象の拡張メタデータの値を返す。対象の拡張メタデータは描画の重複を避けるためパッケージから削除する。
    :param pkg_dict: dictized dataset
    :param key extra key to lookup
    :param default value returned if not found
    """
    extras = pkg_dict['extras'] if 'extras' in pkg_dict else []
    for extra in extras:
        if extra['key'] == key:
            extvalue = extra['value']
            extras.remove(extra)
            return extvalue

    return default


def get_sip4d_default_spatial(local=None):
    bbox = list()
    extent = config.get('ckanext.sip4d.dataset_map_extent', None)
    if extent:
        extents = extent.split(',')
        if len(extents) >= 4:
            bbox = [float(extents[0]), float(extents[1]), float(extents[2]), float(extents[3])]
    if len(bbox) != 4:
        if local == 'ja':
            bbox = [122.5, 20.2, 154.0, 51.5]
        else:
            bbox = [-180, -90, 180, 90]

    coordinates = [[[bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]], [bbox[0], bbox[1]]]]
    spatial = dict()
    spatial['type'] = "Polygon"
    spatial['coordinates'] = coordinates
    return json.dumps(spatial)


def get_sip4d_timerange_value(start, end):
    if not start or not end:
        return ""
    start_date = ""
    end_date = ""
    try:
        DATETIME_FORMAT = '%Y/%m/%d'
        valid_date = parse(start)
        start_date = valid_date.strftime(DATETIME_FORMAT)
        valid_date = parse(end)
        end_date = valid_date.strftime(DATETIME_FORMAT)
    except (TypeError, ValueError) as e:
        return ""

    if start_date and end_date:
        return start_date + " - " + end_date
    return ""


def _attach_timezone(value, timezone):
    """タイムゾーンのない日時に、正しい時差を付与する。"""
    if hasattr(timezone, 'localize'):
        # pytz：曖昧な時刻・存在しない時刻は拒否する。
        return timezone.localize(value, is_dst=None)

    # zoneinfoなど。
    if not datetime_exists(value, timezone):
        raise ValueError('This local time does not exist')
    if datetime_ambiguous(value, timezone):
        raise ValueError('This local time is ambiguous')

    return value.replace(tzinfo=timezone)


def _parse_datetime(value, default_timezone):
    valid_date = parse(value)

    if valid_date.tzinfo is None:
        valid_date = _attach_timezone(
            valid_date, default_timezone
        )

    return valid_date


def _format_datetime(value):
    date_format = '%Y-%m-%dT%H:%M:%S'
    if value.microsecond:
        date_format += '.%f'

    return value.strftime(date_format)


def normalize_information_date(value):
    """API・保存用。タイムゾーンなし入力はUTC。"""
    if value is None or value == '':
        return ''

    valid_date = _parse_datetime(value, pytz.utc)
    return _format_datetime(
        valid_date.astimezone(pytz.utc)
    )


def local_datetime_to_utc(value):
    """画面入力用。タイムゾーンなし入力は表示TZ。"""
    if value is None or value == '':
        return ''

    valid_date = _parse_datetime(
        value, h.get_display_timezone()
    )
    return _format_datetime(
        valid_date.astimezone(pytz.utc)
    )


def get_sip4d_localedatetime(value):
    """保存されたUTC値を画面用の日時へ変換する。"""
    if value is None or value == '':
        return ''

    try:
        valid_date = _parse_datetime(value, pytz.utc)
        return _format_datetime(
            valid_date.astimezone(
                h.get_display_timezone()
            )
        )
    except (TypeError, ValueError, OverflowError):
        log.warning(
            'Invalid information_date: %r', value
        )
        return ''


def get_utcdatetime(value):
    """画面検索条件をSolr用のUTC・Z付き形式へ変換する。"""
    utc_value = local_datetime_to_utc(value)
    return utc_value + 'Z' if utc_value else ''


def get_sip4d_display_timezone_name():
    return str(h.get_display_timezone())


def get_sip4d_local_now():
    return _format_datetime(
        datetime.now(pytz.utc).astimezone(
            h.get_display_timezone()
        )
    )


def build_sip4d_date_filter(
        start, end, field='information_date'):
    allowed_fields = {
        'information_date',
        'metadata_modified',
        'metadata_created',
    }

    if field not in allowed_fields:
        raise tk.ValidationError({
            'ext_search_date_type': [
                'Invalid date field'
            ]
        })

    if not start and not end:
        return ''

    try:
        utc_start = (
            get_utcdatetime(start) if start else '*'
        )
        utc_end = (
            get_utcdatetime(end) if end else '*'
        )

        if (
            start and end
            and parse(utc_start) > parse(utc_end)
        ):
            raise ValueError(
                'Start date must not be after end date'
            )

    except (
        TypeError,
        ValueError,
        OverflowError,
        pytz.InvalidTimeError,
    ) as exc:
        raise tk.ValidationError({
            'information_date': [
                'Invalid date range: {}'.format(exc)
            ]
        })

    return '{}:[{} TO {}]'.format(
        field, utc_start, utc_end
    )


def render_sip4d_datetime(strdatetime, lang):
    """
    SIP4Dで利用する日時情報を文字列に整形して返す
    :param strdatetime:
    :param lang:
    :return:
    """
    if not strdatetime:
        return ""
    try:
        valid_date = parse(strdatetime)
        if lang == 'ja':
            newdate_time = valid_date.strftime(u'%Y{0}%m{1}%d{2} %H{3}%M{4}').format('年', '月', '日', '時', '分')
            return newdate_time
        else:
            datetime_format = '%Y-%m-%dT%H:%M'
            return valid_date.strftime(datetime_format)
    except (TypeError, ValueError) as e:
        print(e)
    return strdatetime


def render_sip4d_datetime_with_timezone(value, lang):
    """UTC値を設定タイムゾーンへ変換し、時差付きで表示する。"""
    if value is None or value == '':
        return ''

    try:
        # タイムゾーンなしの保存値はUTCと解釈する
        utc_date = _parse_datetime(value, pytz.utc)

        local_date = utc_date.astimezone(
            h.get_display_timezone()
        )

        # 既存の言語別日時書式を使用する
        date_text = render_sip4d_datetime(
            _format_datetime(local_date),
            lang,
        )

        # 対象日時のUTCオフセットを取得する
        # 夏時間のあるTZでも、その日時に対応した時差になる
        offset_seconds = int(
            local_date.utcoffset().total_seconds()
        )
        sign = '+' if offset_seconds >= 0 else '-'
        hours, remainder = divmod(abs(offset_seconds), 3600)
        minutes, seconds = divmod(remainder, 60)

        timezone_text = 'UTC{}{:02d}:{:02d}'.format(
            sign, hours, minutes
        )
        if seconds:
            timezone_text += ':{:02d}'.format(seconds)

        return '{} ({})'.format(date_text, timezone_text)

    except (TypeError, ValueError, OverflowError):
        log.warning('Invalid datetime for display: %r', value)
        return ''


def is_sip4d_guests_ban():
    """
    コンフィグのckanext.sip4d.guests_banを確認して、非ログインユーザーの場合は画面表示を抑制する
    :return: Bool
    """
    is_guests_ban = False
    is_ban = config.get('ckanext.sip4d.guests_ban', False)
    if is_ban == 'true' or is_ban == 'True' or is_ban is True:
        is_guests_ban = True
    if not is_guests_ban:
        return True
    return False

def is_sip4d_user_page():
    """
    表示中の画面がuser/login画面ならTrueを返す
    :return: Bool
    """
    if tk.get_endpoint()[0] in ['user', 'login']:
        return True
    return False


def get_sip4d_logo_path():
    """
    SIP4D-CKANのロゴ画像のパス(defalut:/images/logo_SIP4D-CKAN.svg)
    ckanext.sip4d.logo_pathの値を返す
    :return:
    """
    logo_path = config.get('ckanext.sip4d.logo_path', '/images/logo_SIP4D-CKAN.svg')
    return logo_path


def get_sip4d_logo_width():
    """
    ロゴの画面に対する幅（％）を返す
    :return:
    """
    logo_style = config.get('ckanext.sip4d.logo_width_percent', '55')
    logo_style += '%'
    return logo_style


def get_sip4d_organization_title():
    """
    トップページから遷移する組織名を返す
    :return:
    """
    value = config.get('ckanext.sip4d.organization_title', 'SIP4D')
    return value


def get_sip4d_organization_id():
    """
    トップページから遷移する組織のnameを返す
    :return:
    """
    value = config.get('ckanext.sip4d.organization_id', 'sip4d')
    return value


def get_sip4d_site_title():
    """
    トップページに表示するサイトタイトルを返す
    :return:
    """
    site_title = config.get('ckanext.sip4d.site_title', 'SIP4D-CKAN')
    return site_title


def get_sip4d_show_search_flag():
    show_flag = config.get('ckanext.sip4d.show_search_div_flag', False)
    if show_flag == 'true' or show_flag is True:
        return True
    return False


def sip4d_featured_organizations(count=1):
    """
    トップページに並べるナビゲーションのリストを返す
    :param count:
    :return:
    """
    config_orgs = [get_sip4d_organization_id()]
    orgs = sip4d_featured_group_org(get_action='organization_show',
                                    list_action='organization_list',
                                    count=count,
                                    items=config_orgs)
    return orgs


def sip4d_featured_group_org(items, get_action, list_action, count):
    def get_group(dict_id):
        context = {'ignore_auth': True,
                   'limits': {'packages': 5},
                   'for_view': True}
        data_dict = {'id': dict_id,
                     'include_datasets': True}

        try:
            out = logic.get_action(get_action)(context, data_dict)
        except logic.NotFound:
            # log.debug('sip4d_featured_group_org: logic not found')
            return None
        return out

    groups_data = []
    # list of found ids to prevent duplicates
    found = []

    #    for group_name in items + extras:
    for group_name in items:
        log.debug('group_name=' + group_name)

        group = get_group(group_name)
        if not group:
            continue
        # check if duplicate
        if group['id'] in found:
            continue
        found.append(group['id'])
        groups_data.append(group)
        if len(groups_data) == count:
            break

    return groups_data


def get_sip4d_resource_thumbnail_url(resources):
    """
    get package thumbnail url
    resources package.resources
    """
    try:
        # config
        thumbnail_width = config.get('ckanext.sip4d.thumbnail_width', '140px')
        thumbnail_height = config.get('ckanext.sip4d.thumbnail_height', '140px')

        image_dict = dict()
        thumbnail_url = None
        pattern = "^thumbnail.(jpg|png|jpeg|gif)"

        if resources is not None and len(resources) > 0:
            for resource in resources:
                if thumbnail_url is not None:
                    break
                resource_name = resource['name'] if 'name' in resource else None
                if resource_name is not None and re.match(pattern, resource_name, re.IGNORECASE):
                    thumbnail_url = resource['url'] if 'url' in resource else None
        if thumbnail_url is not None:
            image_dict['width'] = thumbnail_width
            image_dict['height'] = thumbnail_height
            image_dict['url'] = thumbnail_url
            return image_dict
    except ValueError as e:
        print(e)
    return None


def get_sip4d_search_item_list():
    """
    configから検索に追加するアイテムリストを取得
    ckanext.sip4d.search_item_list = id1:name2 id2:name2 id3:name3
    title:タイトル notes:説明  author:著作者 tags:タグ disaster_name:災害名　res_format:データ形式
    [{id:"title", name:"タイトル"},{id:"notes", name:"説明"},{id:"author", name:"著作者"},{id:"notes", name:"タグ"}]
    :return list():
    """
    search_item_str = config.get('ckanext.sip4d.search_item_list', None)
    search_dir_list = []
    if search_item_str is not None:
        # search_item_list = search_item_str.split()
        # if len(search_item_list) > 0:
        for search_item_str in search_item_str.split():
            seach_item_list = search_item_str.split(':')
            if len(seach_item_list) == 2:
                search_dir_list.append({'id':seach_item_list[0],
                                        'name':seach_item_list[1]})
    return search_dir_list


def build_sip4d_nav_main(*args):
    """
    Custom ckan.kub.helper build_nav_main function
    """

    output = ''
    sip4d_id = get_sip4d_organization_id()
    sip4d_name = get_sip4d_organization_title()
    if sip4d_id and sip4d_name:
        output += h.literal('<li>') + h.literal(
            '<a href="/organization/' + sip4d_id + u'?sort=score+desc,+metadata_modified+desc">') \
                  + sip4d_name + h.literal('</a>') + h.literal('</li>')

    for item in args:
        menu_item, title, highlight_controllers = (list(item) + [None] * 3)[:3]
        output += h.build_nav_icon(menu_item, title, highlight_controllers=highlight_controllers)
    print(output)
    return output
