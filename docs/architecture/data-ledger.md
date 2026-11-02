# Data ledger: dữ liệu ngoài cuộc thi

> Mọi dữ liệu không thuộc bộ BTC phải có một dòng ở đây **trước khi** dùng để train. Chỉ dùng khi train, không bao giờ nằm trong bài nộp hay inference. Quyết định: [#66](https://github.com/DungNguyen2203/lifemate/issues/66).
>
> Điều kiện: license cho phép dùng để train và phân phối model; phát hành trước 26/10/2026; không TTS (trừ mục 3: operator duyệt D4 01/11, [#232](https://github.com/DungNguyen2203/lifemate/issues/232)); không corpus NC (VIVOS, ChunkFormer, VieGem…).

## 1. FLEURS vi_vn

| Mục | Giá trị |
|---|---|
| Nguồn | `https://huggingface.co/datasets/google/fleurs`, thư mục `data/vi_vn/` |
| Phiên bản | commit `70bb2e84b976b7e960aa89f1c648e09c59f894dd` (lastModified 2026-05-15, trước 26/10/2026); bài báo gốc arXiv 2205.12446 (2022) |
| License | **CC-BY 4.0** (thẻ `license:cc-by-4.0` của repo) |
| NOTICE (bắt buộc kèm khi phân phối model/bài nộp) | "Trained in part on FLEURS (Conneau et al., 2022, arXiv:2205.12446), © Google, licensed under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. Audio was used for ASR fine-tuning only; no FLEURS data is redistributed." |
| Ngày tải | 29/10/2026 |
| Vị trí local | `E:\AI-Cache\datasets\fleurs_vi\` (không track Git) |
| Vị trí HPC | `/datastore/hangdv/lifemate/data/external/fleurs_vi/` (quyền 700) |
| Dùng | `training/external_asr_data.py` → `pairs.jsonl` → `train_asr.py --extra-pairs` (≤ 40% mỗi epoch) |
| Text | Giữ `raw_transcription` (có hoa, dấu câu, chữ số), cùng kiểu với `audio_text` train vốn trộn chữ số ("50 ngàn") và số đọc bằng chữ. Văn bản đọc to (Wikipedia), khác domain hội thoại. |
| Lọc | Bỏ clip > 30s (một cửa sổ Whisper) và câu rỗng; mọi WAV phải 16 kHz mono 16-bit (`read_wav`). Dùng cả train/dev/test của FLEURS làm dữ liệu train (dev của ta là dev291 của cuộc thi). |

**sha256:**

| File | Bytes | sha256 | Nguồn hash |
|---|---:|---|---|
| `train.tsv` | 2,056,005 | `c714df11001942e0d1b3a00c0928828b30beb2e6331786032f7bf75d8ff88563` | tính local |
| `dev.tsv` | 247,001 | `c9bc17cede9765b1c75cb7a608f7066cb6bb6f8245cc75d721a5217a5dffb414` | tính local |
| `test.tsv` | 613,728 | `eb744c2be5f677b49c35527d428a4f647294bd0f67abd790c296e91efaaffb93` | tính local |
| `audio/train.tar.gz` | 1,607,278,457 | `016a568afc1909cfaf9efb1a2fc2f1d3311e646d9b52d05dc2e84ac0c17c34ce` | LFS oid của HF; kiểm lại sau khi tải |
| `audio/dev.tar.gz` | 214,500,592 | `8821a394c99069409b3ce7bb5cd14b10b709f2ee2fea16f42b4701e1cc9ef673` | LFS oid của HF; kiểm lại sau khi tải |
| `audio/test.tar.gz` | 544,139,865 | `b359261216ef14b8eea159abce794e270c2a0be903218cf1e1e8f7c7c1565b5c` | LFS oid của HF; kiểm lại sau khi tải |

Số cặp và số giờ sau lọc: điền khi chạy converter.

## 2. Common Voice vi — chưa dùng

Từ 10/2025 Mozilla chỉ phát hành Common Voice qua Mozilla Data Collective (cần tài khoản và chấp nhận điều khoản); bản trên Hugging Face đã gỡ dữ liệu. Chưa tải. Muốn dùng: operator đăng ký tài khoản, ghi phiên bản (phát hành trước 26/10/2026), license CC0 và sha256 vào mục này trước khi train.

## 3. VieNeu-TTS v3 Turbo (giọng tổng hợp cho ASR, D4)

| Mục | Giá trị |
|---|---|
| Model | `pnnbao-ump/VieNeu-TTS-v3-Turbo` sha `61b85e3d937fbbacb387714180e8182823512523` (lastModified 2026-09-23); codec `OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano` sha `6aa02b01e445cc585582cf0ba480bc3ea6c8dd68` (2026-04-29); SDK PyPI `vieneu==3.8.3` (23/09/2026) |
| License | **Apache-2.0** cả model, preset voice, codec và SDK (thẻ HF `license:apache-2.0`; card: người đọc preset đã đồng ý cho huấn luyện và tổng hợp). Không dùng VieNeu-TTS-0.3B (CC BY-NC) và dataset VieNeu-TTS-140h (metadata CC-BY-NC) |
| NOTICE | "ASR training audio partly synthesized with VieNeu-TTS v3 Turbo (Phạm Nguyễn Ngọc Bảo, Apache-2.0) and MOSS-Audio-Tokenizer-Nano (OpenMOSS-Team, Apache-2.0). No synthesized audio is redistributed." |
| Văn bản đọc | Chỉ transcript train của BTC (`audio_text` câu cuối + lượt user trong history); không bao giờ public. `pairs_split.jsonl` / `pairs_fold.jsonl` bỏ mọi câu mà một mẫu dev của split đó nói |
| Giọng | 25 preset (14 Bắc, 2 Trung: Quang Sơn, Ngọc Trân; 9 Nam; nam/nữ), 2 giọng ngẫu nhiên mỗi câu (seed 20261102), câu có từ miền Trung lấy 1 giọng Trung trước; không clone giọng người thật |
| Dùng | `training/tts_synth.py` (`hpc/tts_synth.sbatch`) → 16 kHz PCM16 → `train_asr.py --extra-pairs` (≤ 40% mỗi epoch). Chỉ khi train, không ở inference |
| Vị trí HPC | `/datastore/hangdv/lifemate/runs/tts_<job>/` |

