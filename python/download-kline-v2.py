import os
import sys
import re
import shutil
import json
from pathlib import Path
from datetime import date
import requests  # 替换urllib.request为requests
from argparse import ArgumentParser, RawTextHelpFormatter, ArgumentTypeError
from enums import *  # 假设enums.py包含必要的常量定义

def get_destination_dir(file_url, folder=None):
    store_directory = os.environ.get('STORE_DIRECTORY')
    if folder:
        store_directory = folder
    if not store_directory:
        store_directory = os.path.dirname(os.path.realpath(__file__))
    return os.path.join(store_directory, file_url)

def get_download_url(file_url):
    return f"{BASE_URL}{file_url}"  # 使用f-string更简洁

def get_all_symbols(type):
    try:
        if type == 'um':
            response = requests.get("https://fapi.binance.com/fapi/v1/exchangeInfo")
        elif type == 'cm':
            response = requests.get("https://dapi.binance.com/dapi/v1/exchangeInfo")
        else:
            response = requests.get("https://api.binance.com/api/v3/exchangeInfo")
        
        # 检查请求是否成功
        response.raise_for_status()
        data = response.json()
        return [symbol['symbol'] for symbol in data['symbols']]  # 使用列表推导式更简洁
    except requests.exceptions.RequestException as e:
        print(f"获取交易对信息失败: {e}")
        return []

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
    download_path = f"{base_path}{file_name}"
    file_prefix = '/Volumes/Ext-Disk'
    
    if folder:
        base_path = os.path.join(folder, base_path)
    
    # 从文件名中提取年份，用于组织文件夹结构
    year = extract_year_from_filename(file_name)
    if year:
        base_path = os.path.join(base_path, year)
    
    save_path = get_destination_dir(os.path.join(file_prefix, base_path, file_name), folder)
    
    if os.path.exists(save_path):
        print(f"\n文件已存在! {save_path}")
        return
    
    # 确保保存目录存在
    save_dir = os.path.dirname(save_path)
    Path(save_dir).mkdir(parents=True, exist_ok=True)

    try:
        download_url = get_download_url(download_path)
        # 使用stream=True进行流式下载
        with requests.get(download_url, stream=True) as response:
            response.raise_for_status()  # 检查请求是否成功
            
            total_size = int(response.headers.get('content-length', 0))
            block_size = 1024  # 1KB
            downloaded_size = 0
            
            with open(save_path, 'wb') as out_file:
                print(f"\n文件下载: {save_path}")
                for data in response.iter_content(block_size):
                    downloaded_size += len(data)
                    out_file.write(data)
                    
                    # 显示进度条
                    if total_size > 0:
                        done = int(50 * downloaded_size / total_size)
                        sys.stdout.write(f"\r[{('#' * done).ljust(50)}] {downloaded_size}/{total_size} bytes")
                        sys.stdout.flush()
            
            print("\n下载完成!")
            
    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            print(f"\n文件未找到: {download_url}")
        else:
            print(f"\nHTTP错误: {e}")
    except requests.exceptions.RequestException as e:
        print(f"\n下载失败: {e}")

def convert_to_date_object(d):
    year, month, day = map(int, d.split('-'))  # 简化写法
    return date(year, month, day)

def get_start_end_date_objects(date_range):
    start, end = date_range.split()
    return convert_to_date_object(start), convert_to_date_object(end)

def match_date_regex(arg_value, pat=re.compile(r'\d{4}-\d{2}-\d{2}')):
    if not pat.match(arg_value):
        raise ArgumentTypeError("日期格式必须为YYYY-MM-DD")
    return arg_value

def check_directory(arg_value):
    if os.path.exists(arg_value):
        while True:
            option = input('文件夹已存在! 是否覆盖? y/n  ')
            if option not in ('y', 'n'):
                print('无效选项!')
                continue
            if option == 'y':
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
        return f'{trading_type_path}/{time_period}/{market_data_type}/{symbol.upper()}/{interval}/'
    return f'{trading_type_path}/{time_period}/{market_data_type}/{symbol.upper()}/'

def get_parser(parser_type):
    parser = ArgumentParser(
        description=f"这是一个下载历史{parser_type}数据的脚本",
        formatter_class=RawTextHelpFormatter
    )
    parser.add_argument(
        '-s', dest='symbols', nargs='+',
        help='单个交易对或多个交易对，用空格分隔'
    )
    parser.add_argument(
        '-y', dest='years', default=YEARS, nargs='+', choices=YEARS,
        help=f'单个年份或多个年份，用空格分隔\n-y 2019 2021 表示下载2019和2021年的{parser_type}'
    )
    parser.add_argument(
        '-m', dest='months', default=MONTHS,  nargs='+', type=int, choices=MONTHS,
        help=f'单个月份或多个月份，用空格分隔\n-m 2 12 表示下载2月和12月的{parser_type}'
    )
    parser.add_argument(
        '-d', dest='dates', nargs='+', type=match_date_regex,
        help='要下载的日期，格式为[YYYY-MM-DD]\n单个日期或多个日期，用空格分隔\n如果未指定，从2020-01-01开始下载'
    )
    parser.add_argument(
        '-startDate', dest='startDate', type=match_date_regex,
        help='开始日期，格式为[YYYY-MM-DD]'
    )
    parser.add_argument(
        '-endDate', dest='endDate', type=match_date_regex,
        help='结束日期，格式为[YYYY-MM-DD]'
    )
    parser.add_argument(
        '-folder', dest='folder', type=check_directory,
        help='存储下载数据的目录'
    )
    parser.add_argument(
        '-skip-monthly', dest='skip_monthly', default=0, type=int, choices=[0, 1],
        help='1表示跳过月度数据下载，默认0'
    )
    parser.add_argument(
        '-skip-daily', dest='skip_daily', default=0, type=int, choices=[0, 1],
        help='1表示跳过每日数据下载，默认0'
    )
    parser.add_argument(
        '-c', dest='checksum', default=0, type=int, choices=[0,1],
        help='1表示下载校验和文件，默认0'
    )
    parser.add_argument(
        '-t', dest='type', required=True, choices=TRADING_TYPE,
        help=f'有效的交易类型: {TRADING_TYPE}'
    )

    if parser_type == 'klines':
        parser.add_argument(
            '-i', dest='intervals', default=INTERVALS, nargs='+', choices=INTERVALS,
            help='单个K线周期或多个周期，用空格分隔\n-i 1m 1w 表示下载1分钟和1周周期的K线'
        )

    return parser
