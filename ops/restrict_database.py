"""Restrict the ShopTheBuild PostgreSQL cluster to its bound App Platform service."""
import os
import requests

CLUSTER = 'ddeff735-59c8-498f-8c02-f7f3bf95d29c'
APP = 'a25fa613-8503-41a9-8ac9-e677044c6111'
BASE = 'https://api.digitalocean.com/v2/databases/' + CLUSTER
RULE = {'type':'app','value':APP}


def apply(client):
    def read(path):
        response = client.get(BASE+path,timeout=20,allow_redirects=False)
        if response.status_code != 200:
            raise RuntimeError(f'Unable to verify database configuration ({response.status_code})')
        return response.json()

    db = read('')['database']
    if (db['id'],db['name'],db['region'],db['engine'],db['status']) != (
            CLUSTER,'shopthebuild-production-syd','syd1','pg','online'):
        raise RuntimeError('Unexpected cluster. No changes made.')

    def rules():
        return [{'type':r['type'],'value':r['value']} for r in read('/firewall')['rules']]

    current = rules()
    if current == [RULE]:
        return 'App-only rule already present'
    if current:
        raise RuntimeError('Existing sources require review before replacement')
    result = client.put(BASE+'/firewall',json={'rules':[RULE]},timeout=20,allow_redirects=False)
    if result.status_code != 204 or rules() != [RULE]:
        raise RuntimeError('App-only rule not confirmed. Check DigitalOcean before retrying.')
    return 'Verified app-only rule'


if __name__ == '__main__':
    token = os.getenv('DIGITALOCEAN_TOKEN')
    if not token:
        raise SystemExit('Missing DIGITALOCEAN_TOKEN with database:read and database:update')
    with requests.Session() as client:
        client.headers.update({'Authorization':'Bearer '+token})
        print(apply(client))
