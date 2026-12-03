"""GPT-2의 토큰 ID, 바이트 경계, 원문 복원을 관찰하는 실습."""

import argparse
import os
from pathlib import Path

import tiktoken


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sentences", nargs="*", default=["I like cats.", "나는 고양이를 좋아한다."]
    )
    args = parser.parse_args()
    # 최초 실행 때 내려받는 어휘·병합 데이터는 Git에 넣지 않는다.
    os.environ.setdefault(
        "TIKTOKEN_CACHE_DIR", str(Path(__file__).resolve().parent / ".cache" / "tiktoken")
    )
    tokenizer = tiktoken.get_encoding("gpt2")
    print(f"tiktoken {tiktoken.__version__} / encoding={tokenizer.name}")
    for sentence in args.sentences:
        # 특수 토큰 모양의 문자열도 이 실습에서는 일반 텍스트로 취급한다.
        token_ids = tokenizer.encode(sentence, disallowed_special=())
        pieces = [tokenizer.decode_single_token_bytes(token) for token in token_ids]
        assert b"".join(pieces) == sentence.encode("utf-8")
        assert tokenizer.decode(token_ids) == sentence
        print(f"\n문장: {sentence!r}")
        print(
            f"문자 {len(sentence)}개 / UTF-8 {len(sentence.encode('utf-8'))}바이트"
            f" / 토큰 {len(token_ids)}개"
        )
        print("토큰 ID:", token_ids)
        print("순서\tID\t바이트(hex)\t단독 UTF-8 해석")
        for index, (token, piece) in enumerate(zip(token_ids, pieces)):
            try:
                display = repr(piece.decode("utf-8"))
            except UnicodeDecodeError:
                display = "<UTF-8 문자의 일부>"
            print(f"{index}\t{token}\t{piece.hex(' ')}\t{display}")
        print("원문 복원: OK")


if __name__ == "__main__":
    main()
