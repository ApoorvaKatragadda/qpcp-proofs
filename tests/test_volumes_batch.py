#!/usr/bin/env python3
"""The draft archive batch: Volumes XVII–XLIX (without XLII) and a companion note, on docs/volumes-batch.html.

One table-driven suite. MANIFEST below binds each file name to its SHA-256, size, page count and label; the public
manifest docs/volumes/batch-xvii-xlix-manifest.json, the tracked PDFs and the page rows must all agree with it.

  1. Files: the tracked batch PDFs are exactly the MANIFEST files, byte for byte (SHA-256 and size of the working
     file and of the Git index blob), each a PDF and marked binary. The tracked PDFs under docs/volumes/ are exactly
     the eight older volumes and these files; the only other tracked PDF is docs/spec/promise.pdf.
  2. Both Volume XLIII files are present as two entries with different names and hashes, each with its own row.
  3. Exclusions: Volume XLII is not tracked, listed or linked, and the page says in one sentence that it is not
     included; no working directory or research controller path is tracked; the sentence saying that Volume XLI is
     not included is absent. Volume XLI is the approved edited copy, identified by its pinned hash; its text layer
     shows the assigned name qpcp_continuation_40-1.pdf exactly once (read from its inflated content streams).
  4. The public manifest equals MANIFEST, names its base commit, and the page shows that file's SHA-256.
  5. Rows: one row per file, in manifest order, whose link, SHA-256, size and page count are the manifest's.
  6. The standing explanation (one block before the table) carries each required sentence exactly once, including
     the exact count and non-adoption sentences and the byte-preservation statement that excepts Volume XLI. Volume
     XLI's row carries its edit disclosure with PDF page 194; the companion note's row carries its provenance
     wording and links to that disclosure, and the note is not presented as a numbered volume.
  7. No self-assessed score appears on the page, in its source, displayed text or attribute values.
  8. The batch decision block: a decision date that is either explicitly not yet recorded or a full dated instant
     (no placeholder), the manifest digest, the exclusions, the screening baseline (main 075de68, S113–S120) and
     its limits, and the archival-only scope.
  9. Admission, counts and credit are unchanged: the files that decide them, the ledgers, the older decisions and
     the older volume PDFs are byte for byte what they were at main 075de68, and none of them names a batch file or
     hash.
 10. The page and the manifest name no maintainer account, email address or local home path.
  Negative cases, on in-memory copies: a missing, changed, extra or swapped PDF; a dropped, reordered or altered
  row; a missing XLIII entry; Volume XLII listed; a dropped standing sentence; the XLI-omission sentence restored; a
  wrong page in the XLI disclosure; the cross-reference dropped; a score added; a wrong manifest digest; a
  placeholder decision date; and an unchanged file altered must each fail.
"""
import hashlib
import html
import json
import re
import subprocess
import sys
import zlib
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "075de6892b911969cd57142eab7d67e60126da74"
PAGE = ROOT / "docs" / "volumes-batch.html"
MANIFEST_FILE = ROOT / "docs" / "volumes" / "batch-xvii-xlix-manifest.json"
# (file, label, pages, bytes, sha256), in page order.
MANIFEST = (
    ('qpcp_continuation_17.pdf', 'Volume XVII', 239, 2076751, '9b2b10240d10bb94b37739e949bee0b6db2ba74dce4e4304597e8f712541c813'),
    ('qpcp_continuation_18.pdf', 'Volume XVIII', 218, 1922244, 'b4683c04dcdbbad8066f6cdc2ce2e370065fc55cfe1b3ae4b6ad7289ab015405'),
    ('qpcp_continuation_19.pdf', 'Volume XIX', 115, 1168570, '98aec3c5ebd786f5ae18677537877745f34073f8ebd58d4aaa7e48764e625f70'),
    ('qpcp_continuation_20.pdf', 'Volume XX', 150, 1492079, '5506fa990946a534aeb3caab0f472b1e6df72e74f75d81ba10300f7edda21883'),
    ('qpcp_continuation_21.pdf', 'Volume XXI', 274, 2074603, '5919cb09285b3aaaecc65b6a983e1d8df5934bb3ba6deb1f9105b3ebc5c24b1f'),
    ('qpcp_continuation_22.pdf', 'Volume XXII', 100, 1007084, 'b1a8bffa1573c0855d15240f2f1d6577e1ad6cd99535a8d81cc90ba9ddf6255b'),
    ('qpcp_continuation_23.pdf', 'Volume XXIII', 68, 795758, '15e53d130a63ed84f75f98e055b80a288eb7b3649a7796d3af91f1c8982c843f'),
    ('qpcp_continuation_24.pdf', 'Volume XXIV', 94, 1112381, 'd715fd2782b16d245b5435fca387928f52f8de7edb84648cf6c197059e1c0e00'),
    ('qpcp_continuation_25.pdf', 'Volume XXV', 58, 764446, '5c78f0911b5ad5123ec800fca3678c2e5aaf98a63363916152a0943bb3a1b4e4'),
    ('qpcp_continuation_26.pdf', 'Volume XXVI', 72, 828863, '7eed7df430663b81ae4fb0a29f09426c651e0cca3c3b313b96086c8c38b0e07f'),
    ('qpcp_continuation_27.pdf', 'Volume XXVII', 121, 763246, 'e88de9f6c5a2b61ff34ea29865c77d4d690f1a00d879ad38d854d47dd0b61771'),
    ('qpcp_continuation_28.pdf', 'Volume XXVIII', 81, 983705, '6c127460c83e9cf71d74b0eb772e3f08945757103bf4aa96208fd041bccf50b7'),
    ('qpcp_continuation_29.pdf', 'Volume XXIX', 30, 347665, 'cbcb5f8d1dd2f365bc992a3cb50c2ccf6f009a7705acdf15b01a6c1a2d466359'),
    ('qpcp_continuation_30.pdf', 'Volume XXX', 53, 514606, 'bee5e6e2ea1c19792538ca8bfa4c7b7954182b21a717de0c680c350b58d25c11'),
    ('qpcp_continuation_31.pdf', 'Volume XXXI', 97, 1122972, 'b8cb07c06c01639531e2837170b3395ab9108b6e46f66999ce9f27d8fde1db26'),
    ('qpcp_continuation_32.pdf', 'Volume XXXII', 194, 1728403, '0c991551068c08cfda99c4874bd2ca6511ac7bd150bd5ae853bb2df3482d8683'),
    ('qpcp_continuation_33.pdf', 'Volume XXXIII', 273, 2164572, 'fb319702f39012349438d336e6c2e6c4038381d4096efdb52f6a017246c04220'),
    ('qpcp_continuation_34.pdf', 'Volume XXXIV', 174, 1288545, '0062ab17e1f48cf04cf871ef0ca0492ee0cf890764d89ce7ebc0454e0df4b1fa'),
    ('qpcp_continuation_35.pdf', 'Volume XXXV', 326, 2196985, '282c119af60d4cb16ec7e35deeef80f95784595813ed583cd424c966cbee259c'),
    ('qpcp_continuation_36.pdf', 'Volume XXXVI', 11, 373528, '27e74e043906e735b41189f98533769e0a6074e5b064f3e588bf3362aa8791d2'),
    ('qpcp_continuation_37.pdf', 'Volume XXXVII', 69, 528498, '593dc8d78dd134ae70bf2d35dd28fbe12ff89830be55735157b37a20020a1f67'),
    ('qpcp_continuation_38.pdf', 'Volume XXXVIII', 164, 1145940, '1e739509341550fec758d25d8faba2b9d7c651b3c02cb10190aae52b860c1b0b'),
    ('qpcp_continuation_39.pdf', 'Volume XXXIX', 255, 1852064, 'f279a461beabdc5331c80931eccb903a53d2bb6dadf49fc7327b1a71536cdbff'),
    ('qpcp_continuation_40.pdf', 'Volume XL', 318, 2109447, '5ba76232f1224112ea32f1a528ac8c15eb59fcdf0f93358ca594986cad9ad6b8'),
    ('qpcp_continuation_40-1.pdf', 'Companion note (not a numbered volume)', 68, 452617, 'f35167ae782ecbf7f60ffd12288b8df690cb2eae095049e97cec897a02f982b7'),
    ('qpcp_continuation_41.pdf', 'Volume XLI', 194, 1759569, '70b2453631a73b9759d14e9e553bdfbc3488ed37b6de1595e522bd06e4a2217e'),
    ('qpcp_continuation_43.pdf', 'Volume XLIII (Run 2)', 116, 700325, 'cf7827f55e55368425f894791fe29895537a0ef5f8d85d3d069a7f28f2e859da'),
    ('qpcp_continuation_43_recovered.pdf', 'Volume XLIII (Reconstructed results and interruption record)', 19, 416076, 'aaef2115ff92e93a3530e27c688fcc7e4f4c6f3a1b4dd80e84c0fd3fc8f3a9e7'),
    ('qpcp_continuation_44.pdf', 'Volume XLIV', 73, 903535, 'dfee87cf3f9cf4cace04596a088209c0ded2580e674f13010cd02fad2c224625'),
    ('qpcp_continuation_45.pdf', 'Volume XLV', 17, 333611, '23145f5a3e089cf1e2b656a8d1d23bffcce0e0dc59d38a57933f24cea15c877c'),
    ('qpcp_continuation_46.pdf', 'Volume XLVI', 56, 450780, 'cdc2e23d27354ef5fa5fb9310dd9fd77d09f1606733eb5e00700bdb780acb4d9'),
    ('qpcp_continuation_47.pdf', 'Volume XLVII', 455, 2076938, 'ed8471e5a98b3e25dc389b85f47413496d502a06ba83cc8fb40d6b3d1c8849ca'),
    ('qpcp_continuation_48.pdf', 'Volume XLVIII', 506, 2828083, '5091a94fcb9854f7a5ddceef6713c3c3faffcacc3026089a6f31eef5e112d639'),
    ('qpcp_continuation_49.pdf', 'Volume XLIX', 90, 992192, '4da71363d93865c5fd6a25dca4f348221d80d4681facb0d22c70c96a59d0b924'),
)
OLD = {"quantum_pcp_research_volumes_I_VII_openai_agents.pdf", "quantum_pcp_continuation_VIII_openai_agents.pdf",
       "quantum_pcp_continuation_IX_codex_agents.pdf", "quantum_pcp_continuation_XI_codex_agents.pdf",
       "quantum_pcp_continuation_XII.pdf", "quantum_pcp_continuation_XIII.pdf",
       "quantum_pcp_continuation_XV_recovered_working.pdf", "quantum_pcp_continuation_XVI_final.pdf"}
XLI = "qpcp_continuation_41.pdf"
NOTE = "qpcp_continuation_40-1.pdf"
EXCLUDED = "qpcp_continuation_42.pdf"
UNCHANGED = {
    "steps.json": "01381a3c07df3a60e331fd91fc199a48c9b7fa9b66678ae11ea6b6c8e02c9b64",
    "step-issues.json": "1471a844f1ea51c197e0dc45dd50aad6eeb19393fe28e8f34e554c44203982ce",
    "QPCP/Statements.lean": "539562539025c974fc72eb3c8c214f8619465022a393b99490899c7a5cf2829c",
    "scripts/build_status.py": "5c50f8a64548add64a69d94634cbec301450c994e8d117b15a630a4302950366",
    "scripts/volumes_ledger.py": "7095705dd8e05892305fafd8d40db89a505edc2d4a3451646460d0862f6eb04d",
    "docs/volumes/ledger.csv": "ebb07ca0137f1f21ed1624f9b12639b479c9c822fd978ae82d4c31389fc52b7c",
    "docs/volumes/ledger.json": "f70ed5f82b0f2db0b7af1d83735d0f84d946d466aea293e0eaddb32c66daaeb6",
    "docs/volumes/ledger-viii.csv": "1902a804d0d0d91f99675effae2d8ffe7df761c7fe224a87a1db1553b00c9943",
    "docs/volumes/ledger-viii.json": "ddb66818fbe36d5a132c16176f49ccc7df8e07318e48d3353ceb21295ef047ed",
    "docs/volumes/questions.json": "1e2d2852c9466069090762e93bd1c8c2ec74e30dd2733ca3f6d599b53259f86d",
    "docs/volumes-ledger.html": "d8028828602c3ff2a117d50cc6aa7a8711088cf3b955bb9ae6454349dce28fee",
    "docs/volumes-questions.html": "28ed6d77c2a1f34c2ca27d589438e8912f3f90b050f9c52ed97c1c4ac989582e",
    "docs/volumes-decision.html": "b9f39465879a6474ae8098f78740c7433738f36fe77b87c238de5e1fd7138e2f",
    "docs/volumes-viii-decision.html": "a055463266e13fe4951202e5e9d1557dc043209274c6fa1053f78bdc3752ed5a",
    "docs/volumes-viii-admissions-decision.html": "52d0ce112604c6a9ed2638860ff90580356095084f6b4c4a0dce46136f721f2f",
    "docs/volumes-viii-ledger-decision.html": "a3168787f925060b270a4b83da86d356a9c284287742cb297b32602f135ba76e",
    "docs/volumes-ix-decision.html": "6d62c0b3dea9a92f5c44b5eb4080d8b0b1d5f476663ffa8a3c672063df89dfdb",
    "docs/volumes-xi-decision.html": "05cf61f7ed65a30e0fb2952dbb5b2bda4a4cdfee23144d46365fcc4add222a72",
    "docs/volumes-xii-decision.html": "1e90bf70834f8f8085150e601787d6dffa8613518da1fa1694d0ca01916b9b0f",
    "docs/volumes-xiii-decision.html": "87403fd844747e666e90e9b84735853332792666f2c5701691641d587b7529a5",
    "docs/volumes-xv-decision.html": "8daad9d463a4d541bf58c517dbcdddd88fcf7fcf768770edfd4602fac38c169b",
    "docs/volumes-xvi-decision.html": "ea43361e67f9dceb30ebaf7a5c70a7e6934ed52cfc6ccc16fd6ea0060c930222",
    "docs/assets/site.js": "d575f0fa02eb362c791b0d51185027d44cb8c7ed6dc1abd1f87d876a34610dac",
    "admissions/S061.md": "5dc74487a7ddc4aa38bcf76604f3969049de8299715a6f18a5e4b6d3c9c4c62b",
    "admissions/S062.md": "d5d8e6a2c61549e03e27042131c55423c15a83c9a3e8e83b31c1c78c4dfce086",
    "admissions/S063.md": "ef672d37bf18b8012b3ff246f3145b5af3e4b65fb08c2aa1e78ceecc25b9a450",
    "admissions/S064.md": "77940ffde6589aed9ae760fb8ff8fd291b1f1ae8936d8cebdcd42af113bfad3d",
    "admissions/S067.md": "73285c797ef53bc85d5d0a27bc8a87f9dda9d4bc863125402b2d0d0022051025",
    "admissions/S069.md": "695452fe71cd226a2332c9a502106f699056c3d46d8bc78cf07c0c85fb6aa919",
    "admissions/S070.md": "b176b2593ccebacb790500ab7a508b240a62af02d4d2edea374f8b435c71f473",
    "admissions/S071.md": "390b9f8d0ae832b4d2ed448d8970c9638c0fda37e68e090d360c7d1b496ce926",
    "admissions/S072.md": "07640163fdfb65d4c15f09c0c4038e871348be27b233d72feaf9413d0507faee",
    "admissions/S076.md": "b2322a75fc8ab81e66f87bffd65ba6ff56df98001f21213ca28abec811059b3a",
    "admissions/S077.md": "362557da335b2bb16d481f2d8fe2bbb013778ed1c7c4d98ffb7523bd745aeaec",
    "admissions/S080.md": "902c4175646a9ce605b0bde5eaa998bad28c008afbcec4910b56a4e219ffa79c",
    "admissions/S081.md": "8147c76d6265227d0dee8040f4d035c7a7c74d3e741ce0bdbfae1b1e2bf07a1a",
    "admissions/S082.md": "32ae83751b1f7eccb9fb20d07f7348ac08ff591ab073a33fdc1fbcff3a906e0d",
    "admissions/S086.md": "211cfac6a96faa60a7d5311bd20e9dbb3375b9edb0e8f5391b90813cf4f59485",
    "admissions/S090.md": "607e647f132e699c856b78809ed82301fd748e60702a567f1ac0d9b6e63c2a3f",
    "admissions/S091.md": "e5a399ec0ece00048491112910ffac79ee1a22eb95d71c577df53b33d4f6ca37",
    "admissions/S094.md": "198715a2cb02c0e85896bf9080a21925b6df48c81f7c9c7ca9d9daa13905029e",
    "admissions/S096.md": "2f7ad190dee2879c1f5813d31a697f09e4fbd79ade4cb3c0816bdb92e7990d35",
    "admissions/S097.md": "9842ec0cf508a10cf033a2bbb2176c65651b7a3ba947e04c0cdacc3a7a6f55e7",
    "admissions/S098.md": "d01704b4166039193f67a4af2e2a106d0bd9f84ae6c88255c6296ed92cdbe5ae",
    "admissions/S101.md": "651e727328bf76a4eeac05b7448eed4d5d27731565abbe8b9f16f2d426e04685",
    "admissions/S104.md": "f24494999a33ce4680584d9f576b5eb51a8bde8b053c3f032ab701e1acbca35b",
    "admissions/S108.md": "e572af16b48efd23110a4d2fc488a9277581ae9858837ca1fd7ece566a4d2e3b",
    "admissions/S109.md": "c7b992b4b5cd402cf54d375c0de06d248332fe665ba66d0206c43bb0e1faf419",
    "admissions/S110.md": "4ef5cd0e96613ca132855e05d39768bc1494d04249fc781c9c09ba6e531b5e79",
    "admissions/S111.md": "174f06742feff66689198a5db996b9a7371379ea68aca8b33e448c4ee066358b",
    "admissions/S112.md": "db34b2f9a9b6d2a75038390e31a74e83a606fee5c76424d79a5042f4ccd45d92",
    "admissions/S113.md": "5da4062e693ebdffedc547cbe5e5cdf1a579d329474d41280115a30027908970",
    "admissions/S114.md": "e36833fd7794c9486b1ec87c76bd8fffa8c2e18ed5a7104034809a878433730c",
    "admissions/S115.md": "a22af987499f128a8ebd8671a55c580073ec8b7d968998bae2edef88028f4881",
    "admissions/S116.md": "ccd97f18ca6507f853a5f899ff841ccb2e39671d50227910235705ff8bdb880a",
    "admissions/S117.md": "13bb2b9b55a7b70fef2f9256da30c67b6d27f9ee99a8bd162be3163ac78e3606",
    "admissions/S118.md": "44ae2390dbf91afa03297c8cc0c8b2b388f80ee8da7e446f3906173269811236",
    "admissions/S119.md": "0777c03639669248b7d35c2dcf48d1f5f21b11074fb7a3924bd444549c46aa85",
    "admissions/S120.md": "90172d61feb5e112075ca163a5b3e8f3453f5a254c31ec0e48cf733835708ea3",
    "admissions/register.md": "aadb782735bd9154fe811f20efbadb09a7d55953ce2b082c71596c467ff61b1f",
    "docs/volumes/quantum_pcp_continuation_IX_codex_agents.pdf": "8c852a45bfae82ae75b770c4b1ecd507a62aecfa95a95a61de4fcb3983da4021",
    "docs/volumes/quantum_pcp_continuation_VIII_openai_agents.pdf": "fbae2dcce6a0600b845e02cd4fce8d9fa8bc356621265ba50f65a031ed28c35b",
    "docs/volumes/quantum_pcp_continuation_XII.pdf": "d965da71ade741700ac84ebec97ae6fba9647ccf784c218e59659dbf9c2c61cb",
    "docs/volumes/quantum_pcp_continuation_XIII.pdf": "34689867ed2e275eda6edd340eca1841f3dde1ff3dd4b34e75afdd7a03ad67c1",
    "docs/volumes/quantum_pcp_continuation_XI_codex_agents.pdf": "7254c94331636a54c58705b8eb9a85f93b8337df9bdb7270c297e59b2825e71d",
    "docs/volumes/quantum_pcp_continuation_XVI_final.pdf": "46b1af11e0f9680092bdbd9c0209a6d6f1cacad97eaaab535950bd8f1115d11f",
    "docs/volumes/quantum_pcp_continuation_XV_recovered_working.pdf": "514af234874f8acc6ae918cffd2218ad2773a8e1668f74aae95a063ab756a8b9",
    "docs/volumes/quantum_pcp_research_volumes_I_VII_openai_agents.pdf": "56f53f74d186443429985a00a8aa06a3ff08c3ccf0d5e925005d3339c47ed9dc",
}
STANDING = (
    "Per the maintainer’s account, every file listed here was written by AI agents operated from Codex; this includes the companion note.",
    "No file has been reviewed by a specialist.",
    "None is an OpenAI publication or endorsement.",
    "Provenance metadata in the files (PDF author fields and embedded Content Credentials) has not been validated.",
    "Claims the manuscripts make about other researchers’ work are the manuscripts’ own and have not been checked.",
    "Publishing these files confers no formal admission, no mapping to project steps, no ledger entry, no count and no contributor credit.",
    "These archived manuscripts do not contribute to the site's verified-step counts. Machine-checked status follows the project's normal verification records.",
    "The site does not adopt the manuscripts' informal self-assessments or claim that this collection resolves the conjecture.",
    "Every PDF here is published byte for byte as supplied, except Volume XLI, which is a disclosed edited copy (see its row).",
)
XLI_TEXT = ("Public edited copy. The maintainer replaced one filename reference on PDF page 194 with qpcp_continuation_40-1.pdf. "
            "Text and page comparisons found no other visible content change. The original is retained privately.")
NOTE_TEXT = "PDF bytes unchanged; public filename assigned by the maintainer; title and PDF author field as found."
XLII_SENTENCE = "Volume XLII is not included in this batch."
XLI_OMISSION = "Volume XLI is not included in this batch."
UNDECIDED = "not yet recorded; the maintainer records it before this page is published"
INSTANT_SHAPE = re.compile(r"[A-Z][a-z]{2} \d{1,2}, \d{4}, (?:1[0-2]|[1-9]):[0-5]\d (?:AM|PM) [A-Z]{3,4} \([+-]\d{2}:\d{2}\)")
SCORE = re.compile(r"(?<![\d/])\d{1,3}\s*/\s*100(?!\d)")
fails = 0


def check(desc, okay, detail=""):
    global fails
    fails += not okay
    print(f"  {'ok  ' if okay else 'FAIL'}  {desc}" + ("" if okay else f": {str(detail)[:400]}"))


def git(*a, text=True):
    out = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=text).stdout
    return out.strip() if text else out


def sha(b):
    return hashlib.sha256(b).hexdigest()


def norm(s):
    return " ".join(html.unescape(s).split())


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.attrs = [], []

    def handle_starttag(self, tag, attrs):
        self.parts.append(" ")
        self.attrs += [v for _, v in attrs if v]

    def handle_endtag(self, tag):
        self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def shown(text):
    p = _Text()
    p.feed(text)
    p.close()
    return " ".join("".join(p.parts).split()), " | ".join(p.attrs)


# ------------------------------------------------------------------ the files

def tj_strings(pdf):
    """The text-showing strings of every Flate stream, inflated from the raw bytes and joined per TJ/Tj."""
    out = []
    for m in re.finditer(rb"stream\r?\n", pdf):
        try:
            z = zlib.decompressobj().decompress(pdf[m.end():m.end() + 4_000_000])
        except zlib.error:
            continue
        s = z.decode("latin-1")
        for t in re.finditer(r"\[((?:\((?:[^()\\]|\\.)*\)|[-\d.\s])*)\]\s*TJ|\(((?:[^()\\]|\\.)*)\)\s*Tj", s):
            out.append("".join(re.findall(r"\(((?:[^()\\]|\\.)*)\)", t.group(1))) if t.group(1) is not None else t.group(2))
    return out


def file_problems(contents, tracked):
    """contents: file name -> bytes (or None if missing); tracked: the tracked docs/volumes PDF names."""
    out = []
    want = {m[0] for m in MANIFEST}
    if tracked != OLD | want:
        out.append(f"tracked PDFs differ: extra {sorted(tracked - OLD - want)}, missing {sorted((OLD | want) - tracked)}")
    for name, _label, _pages, size, digest in MANIFEST:
        b = contents.get(name)
        if b is None:
            out.append(f"{name}: missing")
            continue
        if sha(b) != digest or len(b) != size or b[:5] != b"%PDF-":
            out.append(f"{name}: bytes differ from the manifest")
    return out


tracked = {Path(p).name for p in git("ls-files", "docs/volumes/*.pdf").split()}
contents = {m[0]: (ROOT / "docs" / "volumes" / m[0]).read_bytes() if (ROOT / "docs" / "volumes" / m[0]).is_file() else None
            for m in MANIFEST}
check("1. the tracked batch PDFs are exactly the manifest's files, byte for byte (SHA-256 and size)",
      not file_problems(contents, tracked), file_problems(contents, tracked))
check("1. 34 files in the manifest, all distinct names and hashes",
      len(MANIFEST) == 34 and len({m[0] for m in MANIFEST}) == 34 and len({m[4] for m in MANIFEST}) == 34)
others = sorted(p for p in git("ls-files", "*.pdf").split() if not p.startswith("docs/volumes/"))
check("1. no other tracked PDF anywhere except docs/spec/promise.pdf", others == ["docs/spec/promise.pdf"], others)
for name, _l, _p, _s, digest in MANIFEST:
    rel = f"docs/volumes/{name}"
    blob = git("cat-file", "blob", f":{rel}", text=False)
    attrs = git("check-attr", "binary", "text", "--", rel)
    check(f"1. {name}: Git's index blob is these bytes and the file is marked binary",
          sha(blob) == digest and "binary: set" in attrs and "text: unset" in attrs, (sha(blob)[:16], attrs))

xliii = [m for m in MANIFEST if m[1].startswith("Volume XLIII")]
check("2. both Volume XLIII files are listed, as two entries with different names and hashes",
      len(xliii) == 2 and xliii[0][0] != xliii[1][0] and xliii[0][4] != xliii[1][4], xliii)

paths = git("ls-files").split("\n")
check("3. Volume XLII is not tracked and not in the manifest",
      EXCLUDED not in tracked and all(m[0] != EXCLUDED for m in MANIFEST))
check("3. no working directory or research controller path is tracked",
      not [p for p in paths if re.search(r"Continuation_4[89]/|research_controller", p)])
xli = dict((m[0], m) for m in MANIFEST)[XLI]
xli_text = tj_strings(contents[XLI] or b"")
check("3. Volume XLI is the approved edited copy (pinned hash) and its text shows the assigned name exactly once",
      sha(contents[XLI] or b"") == xli[4] and sum(s.count("qpcp_continuation_40-1.pdf") for s in xli_text) == 1,
      sum(s.count("qpcp_continuation_40-1.pdf") for s in xli_text))
counts = [int(x) for x in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", contents[XLI] or b"")]
check("3. Volume XLI has its 194 pages (the /Count of its page tree)", counts and max(counts) == 194 == xli[2], counts)

# ------------------------------------------------------------------ the manifest and the page

manifest_bytes = MANIFEST_FILE.read_bytes()
manifest = json.loads(manifest_bytes)
check("4. the public manifest lists exactly MANIFEST, in order, and names its base commit",
      [(f["file"], f["label"], f["pages"], f["bytes"], f["sha256"]) for f in manifest["files"]] == list(MANIFEST)
      and manifest["screened_at_main"] == BASE)


def page_problems(page, manifest_digest):
    out = []
    rows = re.findall(r'<tr id="batch-([^"]+)" data-file="([^"]+)">(.*?)</tr>', page, re.S)
    if [r[1] for r in rows] != [m[0] for m in MANIFEST]:
        out.append(f"rows {[r[1] for r in rows]} are not the manifest's files in order")
    by = {r[1]: r[2] for r in rows}
    for name, label, pages, size, digest in MANIFEST:
        row = by.get(name, "")
        if f'<a href="volumes/{name}">PDF</a>' not in row or f"<span data-bytes>{size:,}</span>" not in row \
                or f'<td class="num" data-pages>{pages}</td>' not in row \
                or f'<span class="mono small" data-sha256>{digest}</span>' not in row:
            out.append(f"{name}: row link, size, pages or SHA-256 differ from the manifest")
    if EXCLUDED in page:
        out.append("Volume XLII's file appears on the page")
    i_standing, i_table = page.find('<section id="batch-standing"'), page.find('<table id="batch-table"')
    standing = page[i_standing:page.find("</section>", i_standing)] if i_standing >= 0 else ""
    if not (0 <= i_standing < i_table) or page.count('<section id="batch-standing"') != 1:
        out.append("the standing explanation is not one block before the table")
    for s in STANDING:
        if norm(standing).count(s) != 1 or norm(page).count(s) != 1:
            out.append(f"standing sentence missing or repeated: {s[:60]}")
    flat = norm(page)
    if flat.count(XLII_SENTENCE) != 1:
        out.append("the XLII sentence is missing")
    if XLI_OMISSION in flat:
        out.append("the XLI-omission sentence is present")
    xrow = norm(by.get(XLI, ""))
    if f'<span id="xli-edit">{XLI_TEXT}</span>' not in xrow:
        out.append("XLI's edit disclosure is missing or altered")
    nrow = by.get(NOTE, "")
    if NOTE_TEXT not in norm(nrow) or 'href="#xli-edit"' not in nrow or "<td>Companion note</td>" not in nrow \
            or "Not a numbered volume." not in norm(nrow):
        out.append("the companion note's row lacks its provenance wording, cross-reference or note label")
    text, attrs = shown(page)
    for form, t in (("source", flat), ("displayed", text), ("attributes", attrs)):
        if SCORE.search(t):
            out.append(f"a score on the page ({form}): {SCORE.search(t).group(0)}")
    dec = page[page.find('<h2 id="batch-decision">'):page.find("</main>")]
    date = re.search(r'<span id="batch-decision-date">([^<]*)</span>', dec)
    if not date or not (date.group(1) == UNDECIDED or INSTANT_SHAPE.fullmatch(date.group(1))):
        out.append(f"decision date neither explicitly unrecorded nor a full instant: {date and date.group(1)}")
    if f'<span class="mono" id="batch-manifest-sha256">{manifest_digest}</span>' not in dec:
        out.append("the decision does not show the manifest's SHA-256")
    for needle in ("Volume XLII", "original bytes of Volume XLI", "original file name", "working directories",
                   "research controller", BASE[:7], "S113–S120", "not a full mathematical reading", "archival publication only",
                   "decisions for Volumes I–XVI are unchanged"):
        if needle not in norm(dec) and needle not in norm(page[page.find('<h2 id="batch-overlap">'):]):
            out.append(f"decision block lacks: {needle}")
    return out


page = PAGE.read_text()
digest = sha(manifest_bytes)
problems = page_problems(page, digest)
check("5-8. rows, standing explanation, disclosures, score boundary and decision block all hold", not problems, problems)

watched = sorted({*[ROOT / f for f in UNCHANGED], *(ROOT / "scripts").glob("*"), *(ROOT / "admissions").rglob("*"),
                  *(ROOT / "research").rglob("*")})
hits = []
for p in watched:
    if p.is_file() and p.suffix != ".pdf":
        t = p.read_bytes().decode("utf-8", "replace")
        if any(m[0] in t or m[4] in t for m in MANIFEST) or "volumes-batch" in t:
            hits.append(str(p.relative_to(ROOT)))
check("9. no feed builder, step or admission record, statement file, ledger or older decision names a batch file or hash",
      not hits, hits)
changed = {f: sha((ROOT / f).read_bytes())[:16] for f in UNCHANGED
           if not (ROOT / f).is_file() or sha((ROOT / f).read_bytes()) != UNCHANGED[f]}
check(f"9. the {len(UNCHANGED)} files that decide admission, counts and credit, the ledgers, the older decisions and "
      "the older volume PDFs are unchanged since main 075de68", not changed, changed)

owner = re.search(r'owner:\s*"([^"]+)"', (ROOT / "docs" / "assets" / "site.js").read_text()).group(1)
stem = re.match(r"[A-Za-z]+", owner).group(0)
for name, t in (("volumes-batch.html", page), ("batch-xvii-xlix-manifest.json", manifest_bytes.decode())):
    vis = re.sub(r"<[^>]+>", " ", t)
    check(f"10. {name}: no maintainer account or name, no email address, no local home path",
          owner.lower() not in t.lower() and stem.lower() not in t.lower() and not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", vis)
          and not any(x in t for x in ("/Users/", "/home/", "/private/")))

# ------------------------------------------------------------------ negative cases

first, second = MANIFEST[0], MANIFEST[1]
score = "1" + "2" + "/" + "1" + "00"
for label, mutated in (
        ("a missing PDF", {**contents, first[0]: None}),
        ("a changed byte in a PDF", {**contents, first[0]: contents[first[0]][:-1] + bytes([contents[first[0]][-1] ^ 1])}),
        ("the two XLIII files swapped", {**contents, xliii[0][0]: contents[xliii[1][0]], xliii[1][0]: contents[xliii[0][0]]}),
        ("Volume XLI replaced by other bytes", {**contents, XLI: contents[XLI] + b"%"})):
    check(f"negative: {label} fails", bool(file_problems(mutated, tracked)))
check("negative: an extra tracked PDF fails", bool(file_problems(contents, tracked | {EXCLUDED})))
check("negative: a tracked batch PDF dropped fails", bool(file_problems(contents, tracked - {first[0]})))
rows = re.findall(r'      <tr id="batch-[^"]+" data-file="[^"]+">.*?</tr>\n', page, re.S)
xliii_row = [r for r in rows if f'data-file="{xliii[1][0]}"' in r]
xr = [r for r in rows if f'data-file="{XLI}"' in r]
nr = [r for r in rows if f'data-file="{NOTE}"' in r]
for label, mutated, dg in (
        ("a dropped row", page.replace(rows[3], "", 1), digest),
        ("two rows reordered", page.replace(rows[0] + rows[1], rows[1] + rows[0], 1), digest),
        ("an altered SHA-256 cell", page.replace(f"data-sha256>{first[4]}<", f"data-sha256>{first[4][:-1]}0<", 1), digest),
        ("an altered page count", page.replace(f"data-pages>{first[2]}<", f"data-pages>{first[2] + 1}<", 1), digest),
        ("a link to another file", page.replace(f'href="volumes/{first[0]}"', f'href="volumes/{second[0]}"', 1), digest),
        ("one XLIII row dropped", page.replace(xliii_row[0] if xliii_row else "\0", "", 1), digest),
        ("Volume XLII listed", page.replace(rows[0], rows[0] + rows[0].replace(first[0], EXCLUDED), 1), digest),
        ("the count sentence dropped", page.replace(STANDING[6], "", 1), digest),
        ("the agent-written sentence dropped", page.replace(STANDING[0], "", 1), digest),
        ("the XLI-omission sentence restored", page.replace("</main>", f"<p>{XLI_OMISSION}</p></main>", 1), digest),
        ("the XLII sentence dropped", page.replace(XLII_SENTENCE, "", 1), digest),
        ("a wrong page in the XLI disclosure", page.replace("on PDF page 194 with", "on PDF page 193 with", 1), digest),
        ("the cross-reference dropped", page.replace(nr[0], nr[0].replace('href="#xli-edit"', 'href="#x"'), 1) if nr else "", digest),
        ("the note presented as a volume", page.replace(nr[0], nr[0].replace("<td>Companion note</td>", "<td>XL-1</td>"), 1) if nr else "", digest),
        ("a score in a row", page.replace(rows[2], rows[2].replace("</td>\n      </tr>", f" Progress: {score}</td>\n      </tr>"), 1), digest),
        ("a score in an attribute", page.replace("<table id=", f'<table title="{score}" id=', 1), digest),
        ("an entity-encoded score", page.replace("</main>", f"<p>{score.replace('/', '&#47;')}</p></main>", 1), digest),
        ("a wrong manifest digest", page, "0" * 64),
        ("a placeholder decision date", re.sub(r'(<span id="batch-decision-date">)[^<]*', r"\g<1>[date]", page, count=1), digest),
        ("a date without a time and zone", re.sub(r'(<span id="batch-decision-date">)[^<]*', r"\g<1>Dec 18, 2026", page, count=1), digest)):
    check(f"negative: {label} fails", mutated != "" and bool(page_problems(mutated, dg)))
check("negative cases had rows to mutate", bool(rows and xliii_row and xr and nr))
check("negative: an unchanged file altered is noticed",
      sha((ROOT / "steps.json").read_bytes() + b" ") != UNCHANGED["steps.json"])
check("the dated-instant form is accepted for the decision date",
      not page_problems(page.replace(UNDECIDED, "Dec 18, 2026, 9:00 PM SGT (+08:00)", 1), digest))
print(f"{'FAILED' if fails else 'passed'}: {fails} failure(s)")
sys.exit(1 if fails else 0)
