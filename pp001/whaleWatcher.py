import os
import time
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

# .env ファイルから環境変数を読み込む
load_dotenv()
API_KEY = os.getenv("ETHERSCAN_API_KEY")
CG_API_KEY= "CG-BR1rP7BaHacknBZbiyy1Sjwu"

# 監視対象のアドレス (例: Binance 14 ウォレットアドレス)
TARGET_ADDRESS = "0x28C6c06298d514Db089934071355E5743bf21d60"

# 大口とみなすしきい値 (例: 50 ETH 以上の送金)
WHALE_THRESHOLD_ETH = 50.0

# 5分間隔（秒換算）
INTERVAL_SECONDS = 300

def get_latest_transactions(address):
    """Etherscan APIから対象アドレスの最新トランザクションを最大20件取得する"""
    url = "https://api.etherscan.io/v2/api"
#     url = "https://docs.etherscan.io/v2-migration"
    params = {
        "chainid": "1",          # 【必須】1 は Ethereum Mainnet を指定
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": 0,
        "endblock": 99999999,
        "page": 1,
        "offset": 20,
        "sort": "desc",
        "apikey": API_KEY
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        # 成功時 (statusが "1" の場合)
        if data.get("status") == "1":
            return data.get("result", [])
        
        # NOTOKなどのエラー時 (statusが "0" の場合)
        else:
            # エラーの詳細理由（resultフィールド）を画面に出すように修正
            error_reason = data.get("result", "不明なエラー")
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] APIエラー: {data.get('message')} (理由: {error_reason})")
            return []
            
    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 通信エラーが発生しました: {e}")
        return []

def monitor_whale():
    print(f"=========================================")
    print(f"クジラ監視システムを開始しました。")
    print(f"監視対象: {TARGET_ADDRESS}")
    print(f"大口判定しきい値: {WHALE_THRESHOLD_ETH} ETH")
    print(f"監視間隔: 5分ごと")
    print(f"=========================================\n")

    while True:
        current_time = datetime.now(timezone.utc)
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] データをチェック中...")
        
        tx_list = get_latest_transactions(TARGET_ADDRESS)
        
        whale_tx_count = 0
        for tx in tx_list:
            # エラーがあるトランザクションは除外
            if tx.get("isError") == "1":
                continue
                
            # トランザクションのタイムスタンプを日時に変換
            tx_time = datetime.fromtimestamp(int(tx["timeStamp"]), timezone.utc)
            
            # 過去5分間（300秒以内）の取引かどうかを判定
            time_diff = (current_time - tx_time).total_seconds()
            if time_diff <= INTERVAL_SECONDS:
                
                # 送金額(Wei)をETH単位に変換 (1 ETH = 10^18 Wei)
                eth_value = int(tx["value"]) / 10**18
                
                # しきい値を超えているか確認
                if eth_value >= WHALE_THRESHOLD_ETH:
                    whale_tx_count += 1
                    tx_hash = tx["hash"]
                    from_addr = tx["from"]
                    to_addr = tx["to"]
                    
                    print(f"🚨 【大口送金検知】 {eth_value:.2f} ETH !!!")
                    print(f"   From: {from_addr}")
                    print(f"   To:   {to_addr}")
                    print(f"   Tx:   etherscan.io{tx_hash}")
                    print(f"   時間: {tx_time.strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
                    
        if whale_tx_count == 0:
            print("-> 過去5分間に大口の動きはありませんでした。\n")
            
        # 5分間スリープ（待機）
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    monitor_whale()
