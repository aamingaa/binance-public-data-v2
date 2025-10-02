import requests
import json
import datetime

def fetch_symbols_before_2025():
    url = "https://fapi.binance.com/fapi/v1/exchangeInfo"
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        # 发送请求
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        # 解析JSON响应
        data = response.json()
        symbols = data.get('symbols', [])
        
        valid_symbols = []
        for s in symbols:
            # 基础过滤：确保状态为可交易且包含上线时间字段
            if s.get('status') != 'TRADING' or 'onboardDate' not in s:
                continue
                
            try:
                # 将毫秒时间戳转换为UTC datetime对象
                onboard_datetime = datetime.datetime.fromtimestamp(
                    s['onboardDate'] / 1000, 
                    datetime.timezone.utc
                )
                # 直观判断年份是否小于2025
                if onboard_datetime.year < 2025:
                    valid_symbols.append(s)
            except Exception:
                # 处理时间转换异常（理论上不会出现，保险措施）
                continue
        
        # 按上线时间从早到晚排序
        sorted_by_onboard = sorted(valid_symbols, key=lambda x: x['onboardDate'])
        
        # 提取交易对名称和对应的上线日期（用于验证）
        result = []
        for item in sorted_by_onboard:
            symbol = item['symbol']
            onboard_datetime = datetime.datetime.fromtimestamp(
                item['onboardDate'] / 1000, 
                datetime.timezone.utc
            )
            onboard_date_str = onboard_datetime.strftime('%Y-%m-%d %H:%M:%S UTC')
            result.append(f"{symbol} (上线时间: {onboard_date_str}, 年份: {onboard_datetime.year})")
        
        # 保存结果到文件
        output_file = 'um_symbols_before_2025.txt'
        with open(output_file, 'w') as f:
            for item in sorted_by_onboard:
                f.write(f"{item['symbol']}\n")
                
        print(f"成功筛选并保存了{len(sorted_by_onboard)}个2025年之前上线的交易对到{output_file}")
        # 打印部分结果作为示例
        print("\n部分2025年之前上线的交易对（按上线时间排序）:")
        # for item in result[:100] + (result[-5:] if len(result) > 5 else []):
        #     print(item)
        # for item in result[:100] + (result[-5:] if len(result) > 5 else []):
        for item in result:
            print(item)
            
    except requests.exceptions.RequestException as e:
        print(f"请求发生错误: {e}")
    except json.JSONDecodeError:
        print("无法解析响应为JSON格式")
    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == "__main__":
    fetch_symbols_before_2025()