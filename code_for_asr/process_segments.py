# -*- coding: utf-8 -*-
# process_segments.py (Python 2.7)
import sys
import random
import urllib
import urllib2
import json
import time
import os
import glob

# 配置参数
url_base = 'http://11.176.228.17:18081'
appid = 'wxwxgwxwork'
segsize = int(2e6)

def process(voice_fpath):
    voice_id = 'vrlft_' + ''.join(random.choice('0123456789abcdef') for _ in range(16))
    offset = 0
    
    with open(voice_fpath, 'rb') as fin:
        fin.seek(0, 2)
        total_len = fin.tell()
        fin.seek(0, 0)
        
        while True:
            seg_voice_data = fin.read(segsize)
            if len(seg_voice_data) == 0:
                break
                
            post_params = {
                'appid': appid,
                'voice_id': voice_id,
                'comp_type': 'raw',
                'result_timeline': 2,
                'spk_cluster_num': 0,
                'is_sync': 0,
                'offset': offset,
                'total_len': total_len,
            }
            post_str = json.dumps(post_params)
            print(post_str)
            post_data = post_str + str(chr(0)) + seg_voice_data
            response = urllib2.urlopen(url_base + '/vrlftrans/addvoice?access_token=intertest', post_data).read()
            print(response)
            offset += len(seg_voice_data)
        
        print('done AddVoice')
        print('start Poll')
        post_params = {
            'appid': appid,
            'voice_id': voice_id,
        }
        post_str = json.dumps(post_params)
        
        for x in xrange(1, 60):
            time.sleep(2.0)
            print('Poll #%d' % x)
            response = urllib2.urlopen(url_base + '/vrlftrans/poll?access_token=intertest', post_str).read()
            print(response)
            jresp = json.loads(response)
            if jresp.get('ret') != 0 or jresp.get('progress') == 100:
                break

if __name__ == '__main__':
    if sys.version_info[0:2] != (2,7):
        sys.stderr.write('Please run with python 2.7.x\n')
        exit(1)
    
    # 输出目录
    segments_dir = "/data/workspace/wxasr/segments"
    wav_files = glob.glob(os.path.join(segments_dir, "*.wav"))
    wav_files.sort()  
    
    print("Found %d segments in %s" % (len(wav_files), segments_dir))
    
    for wav_file in wav_files:
        print('Processing: %s' % wav_file)
        process(wav_file)
    
    # 清理临时文件
    for wav_file in wav_files:
        os.remove(wav_file)
    print("All segments processed and cleaned up")