# -*- coding: utf-8 -*-
# IDA batch auto-analysis: wait for completion, save .i64, quit.
import ida_auto
import ida_loader
import ida_kernwin
import ida_nalt

ida_auto.auto_wait()
p = ida_nalt.get_input_file_path()
ida_loader.save_database(ida_loader.get_path(ida_loader.PATH_TYPE_IDB), 0)
print("SAVED_DB_FOR: " + p)
ida_kernwin.qexit(0)
