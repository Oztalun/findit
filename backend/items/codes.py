"""Category and region codes of the police found-item API.

These values are NOT verified against the real API because no service key is
available yet. Compare them with the common-code lookup once a key is issued.
"""

CATEGORIES = {
    "PRA000": "가방",
    "PRO000": "귀금속",
    "PRB000": "도서용품",
    "PRD000": "산업용품",
    "PRQ000": "쇼핑백",
    "PRE000": "스포츠용품",
    "PRR000": "악기",
    "PRK000": "의류",
    "PRF000": "자동차(열쇠)",
    "PRG000": "전자기기",
    "PRH000": "지갑",
    "PRI000": "컴퓨터",
    "PRJ000": "휴대폰",
    "PRZ000": "기타",
}

# Excluded from collection and search because photos show personal information:
# PRC000 서류, PRL000 현금, PRM000 유가증권, PRN000 증명서, PRP000 카드

REGIONS = {
    "LCA000": "서울특별시",
    "LCH000": "강원도",
    "LCI000": "경기도",
    "LCJ000": "경상남도",
    "LCK000": "경상북도",
    "LCL000": "전라남도",
    "LCM000": "전라북도",
    "LCN000": "충청남도",
    "LCO000": "충청북도",
    "LCP000": "제주특별자치도",
    "LCQ000": "광주광역시",
    "LCR000": "대구광역시",
    "LCS000": "대전광역시",
    "LCT000": "부산광역시",
    "LCU000": "울산광역시",
    "LCV000": "인천광역시",
    "LCW000": "세종특별자치시",
}
