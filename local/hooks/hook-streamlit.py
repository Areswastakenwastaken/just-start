# On purpose almost empty. PyInstaller knows how to pack the real Streamlit, which is very big. We have our own small
# one in local/streamlit.py, and this file stops it from packing the real one too.
datas = []
