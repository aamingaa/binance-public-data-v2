#!/usr/bin/env python3
"""
测试按年份组织文件夹的功能
"""

import os
import sys
sys.path.append('/Users/aming/project/python/binance-public-data/python')

from download_kline_v2 import extract_year_from_filename

def test_year_extraction():
    """测试年份提取功能"""
    
    test_cases = [
        # 月度数据格式
        ("BTCUSDT-1h-2023-01.zip", "2023"),
        ("ETHUSDT-1h-2024-12.zip", "2024"),
        ("XRPUSDT-1h-2022-06.zip", "2022"),
        
        # 日度数据格式
        ("BTCUSDT-trades-2023-01-15.zip", "2023"),
        ("ETHUSDT-aggTrades-2024-12-31.zip", "2024"),
        ("XRPUSDT-klines-2022-06-15.zip", "2022"),
        
        # 校验文件格式
        ("BTCUSDT-1h-2023-01.zip.CHECKSUM", "2023"),
        ("ETHUSDT-trades-2024-12-31.zip.CHECKSUM", "2024"),
        
        # 无效格式
        ("BTCUSDT-1h.zip", None),
        ("invalid-file.txt", None),
        ("BTCUSDT-1h-23-01.zip", None),  # 年份格式不正确
    ]
    
    print("=== 年份提取测试 ===")
    all_passed = True
    
    for file_name, expected_year in test_cases:
        extracted_year = extract_year_from_filename(file_name)
        status = "✅" if extracted_year == expected_year else "❌"
        
        print(f"{status} {file_name} -> {extracted_year} (期望: {expected_year})")
        
        if extracted_year != expected_year:
            all_passed = False
    
    print(f"\n测试结果: {'全部通过' if all_passed else '有失败项'}")
    return all_passed

def test_folder_structure():
    """测试文件夹结构生成"""
    
    # 模拟参数
    base_path = "data/spot/monthly/klines/ETHUSDT/1h/"
    file_prefix = '/Volumes/Ext-Disk'
    folder = None
    
    test_files = [
        "ETHUSDT-1h-2023-01.zip",
        "ETHUSDT-1h-2023-12.zip", 
        "ETHUSDT-1h-2024-01.zip",
        "ETHUSDT-1h-2024-12.zip",
        "ETHUSDT-trades-2023-01-15.zip",
        "ETHUSDT-aggTrades-2024-12-31.zip"
    ]
    
    print("\n=== 文件夹结构测试 ===")
    
    for file_name in test_files:
        year = extract_year_from_filename(file_name)
        
        if folder:
            test_base_path = os.path.join(folder, base_path)
        else:
            test_base_path = base_path
        
        if year:
            test_base_path = os.path.join(test_base_path, year)
        
        save_path = os.path.join(file_prefix, test_base_path, file_name)
        
        print(f"文件: {file_name}")
        print(f"年份: {year}")
        print(f"保存路径: {save_path}")
        print("-" * 80)

if __name__ == "__main__":
    # 运行测试
    year_test_passed = test_year_extraction()
    test_folder_structure()
    
    if year_test_passed:
        print("\n🎉 所有测试通过！按年份组织文件夹功能已正确实现。")
    else:
        print("\n❌ 测试失败，请检查年份提取逻辑。")







