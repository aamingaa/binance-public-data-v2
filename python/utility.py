import os, sys, re, shutil
import json
from pathlib import Path
from datetime import *
import requests
from argparse import ArgumentParser, RawTextHelpFormatter, ArgumentTypeError
from enums import *

def get_destination_dir(file_url, folder=None):
  store_directory = os.environ.get('STORE_DIRECTORY')
  if folder:
    store_directory = folder
  if not store_directory:
    store_directory = os.path.dirname(os.path.realpath(__file__))
  return os.path.join(store_directory, file_url)

def get_download_url(file_url):
  return "{}{}".format(BASE_URL, file_url)

def get_download_log_path(save_path):
  log_file = os.environ.get('DOWNLOAD_LOG_FILE')
  if log_file:
    return log_file
  if save_path.startswith('/Volumes/Ext-Disk/'):
    return '/Volumes/Ext-Disk/data/downloaded_files.log'
  return os.path.join(os.path.dirname(os.path.realpath(__file__)), 'downloaded_files.log')

def get_fallback_download_log_path(save_path):
  return os.path.join(os.path.dirname(save_path), 'downloaded_files.log')

def record_downloaded_file(status, download_url, save_path, file_size=0, message=''):
  downloaded_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
  log_line = "{}\t{}\t{} bytes\t{}\t{}\t{}\n".format(downloaded_at, status, file_size, download_url, save_path, message)
  log_paths = [get_download_log_path(save_path), get_fallback_download_log_path(save_path)]

  for log_path in log_paths:
    try:
      Path(os.path.dirname(log_path) or '.').mkdir(parents=True, exist_ok=True)
      with open(log_path, 'a') as log_file:
        log_file.write(log_line)
      return log_path
    except OSError as e:
      print("\nUnable to write download log {}: {}".format(log_path, str(e)))

  return None

def get_all_symbols(type):
  if type == 'um':
    response = requests.get("https://fapi.binance.com/fapi/v1/exchangeInfo")
  elif type == 'cm':
    response = requests.get("https://dapi.binance.com/dapi/v1/exchangeInfo")
  else:
    response = requests.get("https://api.binance.com/api/v3/exchangeInfo")
  response.raise_for_status()
  return list(map(lambda symbol: symbol['symbol'], response.json()['symbols']))

def extract_year_from_filename(file_name):
  """从文件名中提取年份"""
  import re
  
  # 匹配文件名中的年份模式
  # 支持多种格式：
  # 1. SYMBOL-INTERVAL-YEAR-MONTH.zip (月度数据)
  # 2. SYMBOL-TYPE-DATE.zip (日度数据，DATE格式为YYYY-MM-DD)
  # 3. SYMBOL-TYPE-YEAR-MONTH.zip (月度数据)
  
  patterns = [
    r'(\d{4})-\d{2}\.zip$',  # 匹配 YYYY-MM.zip 格式
    r'(\d{4})-\d{2}-\d{2}\.zip$',  # 匹配 YYYY-MM-DD.zip 格式
    r'(\d{4})-\d{2}\.zip\.CHECKSUM$',  # 匹配校验文件
    r'(\d{4})-\d{2}-\d{2}\.zip\.CHECKSUM$'  # 匹配校验文件
  ]
  
  for pattern in patterns:
    match = re.search(pattern, file_name)
    if match:
      return match.group(1)
  
  return None

def download_file(base_path, file_name, date_range=None, folder=None):
  download_path = "{}{}".format(base_path, file_name)
  file_prefix = '/Volumes/Ext-Disk'
  # file_prefix = '/Users/aming/data/ETHUSDT/fundingRate'
  
  if folder:
    base_path = os.path.join(folder, base_path)
  
  # 从文件名中提取年份，用于组织文件夹结构
  year = extract_year_from_filename(file_name)
  if year:
    base_path = os.path.join(base_path, year)
  
  save_path = get_destination_dir(os.path.join(file_prefix, base_path, file_name), folder)
  download_url = get_download_url(download_path)
  
  if os.path.exists(save_path):
    print("\nfile already exists! {}".format(save_path))
    record_downloaded_file('EXISTS', download_url, save_path, os.path.getsize(save_path), 'file already exists')
    return
  
  # 确保保存目录存在（在硬编码前缀下）
  save_dir = os.path.dirname(save_path)
  if not os.path.exists(save_dir):
    Path(save_dir).mkdir(parents=True, exist_ok=True)

  try:
    response = requests.get(download_url, stream=True)
    response.raise_for_status()
    
    length = response.headers.get('content-length')
    if length:
      length = int(length)
      blocksize = max(4096, length//100)
    else:
      blocksize = 4096

    with open(save_path, 'wb') as out_file:
      dl_progress = 0
      print("\nFile Download: {}".format(save_path))
      for chunk in response.iter_content(chunk_size=blocksize):
        if chunk:
          dl_progress += len(chunk)
          out_file.write(chunk)
          if length:
            done = int(50 * dl_progress / length)
            sys.stdout.write("\r[%s%s]" % ('#' * done, '.' * (50-done)))
            sys.stdout.flush()
      log_path = record_downloaded_file('DOWNLOADED', download_url, save_path, dl_progress, 'download completed')
      if log_path:
        print("\nLogged downloaded file: {}".format(log_path))

  except requests.exceptions.RequestException as e:
    print("\nFile not found or download error: {}".format(download_url))
    print("Error: {}".format(str(e)))
    record_downloaded_file('FAILED', download_url, save_path, 0, str(e))
    pass

def convert_to_date_object(d):
  year, month, day = [int(x) for x in d.split('-')]
  date_obj = date(year, month, day)
  return date_obj

def get_start_end_date_objects(date_range):
  start, end = date_range.split()
  start_date = convert_to_date_object(start)
  end_date = convert_to_date_object(end)
  return start_date, end_date

def match_date_regex(arg_value, pat=re.compile(r'\d{4}-\d{2}-\d{2}')):
  if not pat.match(arg_value):
    raise ArgumentTypeError
  return arg_value

def check_directory(arg_value):
  if os.path.exists(arg_value):
    while True:
      option = input('Folder already exists! Do you want to overwrite it? y/n  ')
      if option != 'y' and option != 'n':
        print('Invalid Option!')
        continue
      elif option == 'y':
        shutil.rmtree(arg_value)
        break
      else:
        break
  return arg_value

def raise_arg_error(msg):
  raise ArgumentTypeError(msg)

def get_path(trading_type, market_data_type, time_period, symbol, interval=None):
  trading_type_path = 'data/spot'
  if trading_type != 'spot':
    trading_type_path = f'data/futures/{trading_type}'
  if interval is not None:
    path = f'{trading_type_path}/{time_period}/{market_data_type}/{symbol.upper()}/{interval}/'
  else:
    path = f'{trading_type_path}/{time_period}/{market_data_type}/{symbol.upper()}/'
  return path

def get_parser(parser_type):
  parser = ArgumentParser(description=("This is a script to download historical {} data").format(parser_type), formatter_class=RawTextHelpFormatter)
  parser.add_argument(
      '-s', dest='symbols', nargs='+',
      help='Single symbol or multiple symbols separated by space')
  parser.add_argument(
      '-y', dest='years', default=YEARS, nargs='+', choices=YEARS,
      help='Single year or multiple years separated by space\n-y 2019 2021 means to download {} from 2019 and 2021'.format(parser_type))
  parser.add_argument(
      '-m', dest='months', default=MONTHS,  nargs='+', type=int, choices=MONTHS,
      help='Single month or multiple months separated by space\n-m 2 12 means to download {} from feb and dec'.format(parser_type))
  parser.add_argument(
      '-d', dest='dates', nargs='+', type=match_date_regex,
      help='Date to download in [YYYY-MM-DD] format\nsingle date or multiple dates separated by space\ndownload from 2020-01-01 if no argument is parsed')
  parser.add_argument(
      '-startDate', dest='startDate', type=match_date_regex,
      help='Starting date to download in [YYYY-MM-DD] format')
  parser.add_argument(
      '-endDate', dest='endDate', type=match_date_regex,
      help='Ending date to download in [YYYY-MM-DD] format')
  parser.add_argument(
      '-folder', dest='folder', type=check_directory,
      help='Directory to store the downloaded data')
  parser.add_argument(
      '-skip-monthly', dest='skip_monthly', default=0, type=int, choices=[0, 1],
      help='1 to skip downloading of monthly data, default 0')
  parser.add_argument(
      '-skip-daily', dest='skip_daily', default=0, type=int, choices=[0, 1],
      help='1 to skip downloading of daily data, default 0')
  parser.add_argument(
      '-c', dest='checksum', default=0, type=int, choices=[0,1],
      help='1 to download checksum file, default 0')
  parser.add_argument(
      '-t', dest='type', required=True, choices=TRADING_TYPE,
      help='Valid trading types: {}'.format(TRADING_TYPE))

  if parser_type == 'klines' or parser_type == 'fundingRate':
    parser.add_argument(
      '-i', dest='intervals', default=INTERVALS, nargs='+', choices=INTERVALS,
      help='single kline interval or multiple intervals separated by space\n-i 1m 1w means to download klines interval of 1minute and 1week')


  return parser
