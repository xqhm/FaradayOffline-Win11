@echo off
chcp 65001 >nul
echo 合并 44 个分卷,请稍候...
copy /b part_00+part_01+part_02+part_03+part_04+part_05+part_06+part_07+part_08+part_09+part_10+part_11+part_12+part_13+part_14+part_15+part_16+part_17+part_18+part_19+part_20+part_21+part_22+part_23+part_24+part_25+part_26+part_27+part_28+part_29+part_30+part_31+part_32+part_33+part_34+part_35+part_36+part_37+part_38+part_39+part_40+part_41+part_42+part_43 FaradayOffline_Win11.zip
if exist FaradayOffline_Win11.zip (
  echo 合并完成,开始解压到当前目录...
  tar -xf FaradayOffline_Win11.zip
  echo 完成!双击 FaradayOffline\Faraday.exe 启动
) else (
  echo 合并失败:请确认所有 part_ 分卷都在同一目录
)
pause
