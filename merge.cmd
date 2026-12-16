@echo off
chcp 65001 >nul
echo 合并 130 个分卷...
copy /b chunk_000+chunk_001+chunk_002+chunk_003+chunk_004+chunk_005+chunk_006+chunk_007+chunk_008+chunk_009+chunk_010+chunk_011+chunk_012+chunk_013+chunk_014+chunk_015+chunk_016+chunk_017+chunk_018+chunk_019+chunk_020+chunk_021+chunk_022+chunk_023+chunk_024+chunk_025+chunk_026+chunk_027+chunk_028+chunk_029+chunk_030+chunk_031+chunk_032+chunk_033+chunk_034+chunk_035+chunk_036+chunk_037+chunk_038+chunk_039+chunk_040+chunk_041+chunk_042+chunk_043+chunk_044+chunk_045+chunk_046+chunk_047+chunk_048+chunk_049+chunk_050+chunk_051+chunk_052+chunk_053+chunk_054+chunk_055+chunk_056+chunk_057+chunk_058+chunk_059+chunk_060+chunk_061+chunk_062+chunk_063+chunk_064+chunk_065+chunk_066+chunk_067+chunk_068+chunk_069+chunk_070+chunk_071+chunk_072+chunk_073+chunk_074+chunk_075+chunk_076+chunk_077+chunk_078+chunk_079+chunk_080+chunk_081+chunk_082+chunk_083+chunk_084+chunk_085+chunk_086+chunk_087+chunk_088+chunk_089+chunk_090+chunk_091+chunk_092+chunk_093+chunk_094+chunk_095+chunk_096+chunk_097+chunk_098+chunk_099+chunk_100+chunk_101+chunk_102+chunk_103+chunk_104+chunk_105+chunk_106+chunk_107+chunk_108+chunk_109+chunk_110+chunk_111+chunk_112+chunk_113+chunk_114+chunk_115+chunk_116+chunk_117+chunk_118+chunk_119+chunk_120+chunk_121+chunk_122+chunk_123+chunk_124+chunk_125+chunk_126+chunk_127+chunk_128+chunk_129 FaradayOffline_Win11.zip
if exist FaradayOffline_Win11.zip (
  echo 合并完成,开始解压...
  tar -xf FaradayOffline_Win11.zip
  echo 完成!双击 FaradayOffline\Faraday.exe 启动
) else (
  echo 合并失败
)
pause
