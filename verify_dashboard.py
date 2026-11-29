from streamlit.testing.v1 import AppTest
a=AppTest.from_file('dashboard.py',default_timeout=90).run()
assert not a.exception,[str(x.value) for x in a.exception]
a.selectbox[0].set_value('ACB').run()
assert not a.exception,[str(x.value) for x in a.exception]
a.multiselect[0].set_value(['HOSE']).run()
assert not a.exception,[str(x.value) for x in a.exception]
print('Dashboard initial load, ACB selection, HOSE filter: PASS')
