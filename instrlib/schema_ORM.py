from instrlib.schema import Schema

schema_ORM = Schema()
schema_ORM.add('create', [str, str])
schema_ORM.add('delete', [str, str, str])
schema_ORM.add('execute', [str, str, str, str])
schema_ORM.add('read', [str, str, str, str])
schema_ORM.add('write', [str, str, str, str, str])