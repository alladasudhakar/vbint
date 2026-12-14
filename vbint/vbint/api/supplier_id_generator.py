import frappe
from frappe.model.naming import make_autoname
from vbint.vbintlog import vbilog as log
from vbint.vbint.update_supplier_id import get_suplier_id_series


@frappe.whitelist()
def generate_supplier_id(doc, method):
   if doc.is_new():
      log.info("generate_supplier_id() details - " + str(doc))
      """
      log.info("gstin - " + str(doc.gstin))
      log.info("supplier_group - " + str(doc.supplier_group))
      spgSplits = str(doc.supplier_group).split("-")
      if len(spgSplits) > 0:
         log.info("spgSplits[0] - " + spgSplits[0])
      # 2. Determine your intended structural Primary Key ID
      if doc.gstin is not None and doc.supplier_group is not None:
         gst_prefix = doc.gstin.upper()[:2]
         try:
            if not str(doc.name).startswith(gst_prefix):
               parsg = frappe.db.get_value("Supplier Group", doc.supplier_group,
                                           "parent_supplier_group")
               log.info("parent_supplier_group = " + str(parsg))
               if parsg is not None:
                  psg = str(parsg.upper())
                  naming_series_format = get_suplier_id_series(
                     psg=psg, gst_prefix=gst_prefix)
                  newSupAutoName = make_autoname(naming_series_format)
                  doc.name = newSupAutoName
                  doc.save()
         except Exception as e:
            frappe.log_error(title="Rename Doc Error",
                             message=frappe.get_traceback())
            log.info(f"rename failed.")
      log.info("generate_supplier_id() completed")
      """


@frappe.whitelist()
def update_supplier_id(doc, method):
   # 1. Skip if this is a brand new document (autoname handles creation)
   log.info("update_supplier_id details - " + str(doc))
   if doc.is_new():
      return
   """
   # 1. Convert the Frappe Document object into a standard Python dictionary
   doc_dict = doc.as_dict()
   log.info("update_supplier_id details - " + str(doc_dict))
   log.info("update_supplier_id gstin - " + str(doc.gstin))
   log.info("update_supplier_id supplier_group - " + str(doc.supplier_group))
   spgSplits = str(doc.supplier_group).split("-")
   if len(spgSplits) > 0:
      log.info("spgSplits[0] - " + spgSplits[0])
   # 2. Determine your intended structural Primary Key ID
   if doc.gstin is not None and doc.supplier_group is not None:
      gst_prefix = doc.gstin.upper()[:2]
      try:
         if not str(doc.name).startswith(gst_prefix):
            parsg = frappe.db.get_value("Supplier Group", doc.supplier_group,
                                        "parent_supplier_group")
            log.info("parent_supplier_group = " + str(parsg))
            if parsg is not None:
               psg = str(parsg.upper())
               naming_series_format = get_suplier_id_series(
                  psg=psg, gst_prefix=gst_prefix)
               newSupName = make_autoname(naming_series_format)
               log.info("update_supplier_id new_name - " +
                        str(newSupName) + " -- doc.name = " + doc.name)
               # 3. Preserve the actual Supplier Name exactly as it stands
               original_supplier_name = doc.supplier_name
               # 4. Fire the deferred structural rename against the unique ID
               frappe.enqueue(
                  # Path to the function below
                  "vbint.vbint.api.supplier_id_generator.execute_sequential_rename",
                  doctype="Supplier",
                  old_id=doc.name,
                  new_id=newSupName,
                  original_supplier_name=original_supplier_name,
                  enqueue_after_commit=True
               )
               log.info(f"after frappe.enqueue with parameters")
         return f"Successfully renamed {doc.name}."

      except Exception as e:
         frappe.log_error(title="Rename Doc Error",
                          message=frappe.get_traceback())
         log.info(f"rename failed.")
         frappe.throw("Failed to rename document.")
   """


def execute_sequential_rename(doctype, old_id, new_id, original_supplier_name):
   """Executes sequentially inside the background worker thread."""
   log.info(f"execute_sequential_rename() called")
   log.info(
      f"doctype = {doctype} -- old_id = {old_id} --- new_id = {new_id} --- original_supplier_name = {original_supplier_name}")
   # Step 1: Perform the structural rename across all tables
   frappe.enqueue(
      "frappe.model.rename_doc.rename_doc",
      doctype="Supplier",
      old=old_id,
      new=new_id,
      enqueue_after_commit=True,
      force=True,
      ignore_permissions=True,
      now=True  # Runs synchronously
   )
   log.info(f"step 1 rename completed")
   # Step 2: Now that the rename is 100% complete on this thread,
   # safely restore the original supplier_name field.
   frappe.db.set_value(
       doctype,
       new_id,
       "supplier_name",
       original_supplier_name,
       update_modified=False  # Prevents changing the modified timestamp if undesired
   )
   log.info(f"step 2 original supplier name updated")

   # Step 3: Commit the thread's transaction
   frappe.db.commit()
   log.info(f"step 3 db commit")
