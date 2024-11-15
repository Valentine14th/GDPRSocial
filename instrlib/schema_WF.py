from instrlib.schema import Schema

schema_WF = Schema()
schema_WF.add('input', [str, str, str, str])
schema_WF.add('output', [str, str, str, str])