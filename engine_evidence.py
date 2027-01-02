"""Offline comparison of trusted, server-side records. Never authorises parts."""
import re


def corroborated_engine(vin, motorweb, factory_rows):
    """Require one Australian manufacturer build sheet for this complete VIN.

    Only ingest reviewed manufacturer records. A badge, displacement, model
    year, WMI, free text or a generic VIN decoder cannot supply this proof.
    """
    if not isinstance(vin, str) or not re.fullmatch('[A-HJ-NPR-Z0-9]{17}', vin):
        return None
    if not isinstance(motorweb, dict) or not isinstance(factory_rows, (list, tuple)):
        return None
    if not all(isinstance(row, dict) for row in factory_rows):
        return None
    rows = [row for row in factory_rows if row.get('vin') == vin]
    if len(rows) != 1 or motorweb.get('vin') != vin:
        return None
    sheet = rows[0]
    if sheet.get('market') != 'AU' or not isinstance(sheet.get('document_id'), str) or not sheet['document_id'].strip():
        return None
    for key in ('make', 'model', 'year', 'variant', 'body-style', 'engine-code', 'drivetrain', 'transmission-code'):
        value = motorweb.get(key)
        if not isinstance(value, str) or not value.strip() or value != sheet.get(key):
            return None
    if sheet['drivetrain'] not in {'RWD','FWD','AWD','4WD'}:
        return None
    if sheet['transmission-code'].upper() in {'UNKNOWN','NA','NONE','TBC','N/A'}:
        return None
    if not re.fullmatch('[0-9]{4}', sheet['year']):
        return None
    code = sheet['engine-code']
    if re.fullmatch('[A-Z0-9][A-Z0-9.-]{1,23}', code) and code not in {'UNKNOWN','NA','NONE','TBC'}:
        return code
    return None


def inspect_projection(xml):
    """Count potential field names in a trusted UAT XML sample without logging values."""
    import xml.etree.ElementTree as ET
    if not isinstance(xml, bytes) or len(xml) > 262144:
        raise ValueError('Expected a bounded MotorWeb XML sample')
    root = ET.fromstring(xml)
    if root.tag != 'auto-description':
        raise ValueError('Expected auto-description')
    rows = root.findall('vehicle')
    return {name: sum(bool((row.findtext(name) or '').strip()) for row in rows)
            for name in ('vin', 'engine-code', 'engine', 'engine-number', 'variant', 'body-style', 'drivetrain', 'transmission-code')}


if __name__ == '__main__':
    import json
    import sys
    try:
        print(json.dumps(inspect_projection(sys.stdin.buffer.read(262145))))
    except Exception:
        sys.exit('Could not read a valid MotorWeb UAT sample.')
