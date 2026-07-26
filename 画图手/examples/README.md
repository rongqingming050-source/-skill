# 画图手最小示例

本目录只用于模板烟测，不属于正式论文数据。正式图必须把真实、可追溯的 CSV/JSON 结果通过 `pipeline` 或 `templates/matplotlib/dispatcher.py` 重新生成。

运行全部模板烟测：

```powershell
python -m unittest discover -s 画图手/tests -p "test_*.py" -v
```

每个模板的最小调用、输入形态和预期输出见 `minimal_chart_jobs.yaml`。测试会在临时目录生成 PDF/PNG 并自动删除，不会把合成数据写入正式图表目录。
