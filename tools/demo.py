"""Packs the pilot for the demo page, which needs no server: studio/?demo . Lines without a recording play silently, with captions.   python tools/demo.py"""
import json, os, random, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R); os.environ['LINDA_SILENT'] = '1'
from parlour import schedule, script, server
D = os.path.join(R, 'studio', 'demo'); os.makedirs(D, exist_ok=True); S = script.folder(os.path.join(R, 'episodes', 'pilot')) + [schedule.bumper(['The Collective Reading', 'The Ex Files', 'The Zodiac Report', 'The Crystal Ball'], random.Random(3))]
json.dump({'segments': [server.give({'air': f'demo-{i}', 'seg': s}) for i, s in enumerate(S)]}, open(os.path.join(D, 'show.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print(len(S), 'segments', os.path.getsize(os.path.join(D, 'show.json')) // 1000, 'KB')
