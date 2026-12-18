import { useState, useRef, useId, useEffect } from "react";
import {
  ApiError,
  type Actor,
  type Items,
  type Role,
  useGet,
  useChange,
  cache,
} from "../api/client";
import { Problem, State } from "../components/Common";

function NameField({ name, error }: { name?: string; error: Error | null }) {
  const ref = useRef<HTMLInputElement>(null);
  const messageId = useId();
  useEffect(() => {
    if (error) ref.current?.focus();
  }, [error]);
  return (
    <div>
      <label>
        Job Role name
        <input
          name="name"
          ref={ref}
          required
          maxLength={80}
          defaultValue={name}
          aria-invalid={!!error}
          aria-describedby={error ? messageId : undefined}
        />
      </label>
      {error && (
        <p id={messageId} className="notice bad" role="alert">
          {error.message}
        </p>
      )}
    </div>
  );
}

function RoleActions({ role }: { role: Role }) {
  const change = useChange();
  const [editing, setEditing] = useState(false);
  const path = "/job-roles/" + role.id;
  const error = change.error;
  useEffect(() => {
    if (error instanceof ApiError && error.status === 404)
      void cache.invalidateQueries({ queryKey: ["/job-roles"] });
  }, [error]);
  return (
    <td>
      {editing ? (
        <form
          className="row bottom"
          onSubmit={(e) => {
            e.preventDefault();
            change.mutate({
              path,
              method: "PATCH",
              body: { name: new FormData(e.currentTarget).get("name") },
              done: () => setEditing(false),
            });
          }}
        >
          <NameField name={role.name} error={change.error} />
          <button disabled={change.isPending}>Save</button>
          <button
            type="button"
            className="plain"
            disabled={change.isPending}
            onClick={() => {
              change.reset();
              setEditing(false);
            }}
          >
            Cancel
          </button>
        </form>
      ) : (
        <div className="row">
          <button
            className="plain"
            disabled={change.isPending}
            onClick={() => {
              change.reset();
              setEditing(true);
            }}
          >
            Rename
          </button>
          <button
            className="plain"
            disabled={change.isPending}
            onClick={() =>
              change.mutate({
                path: path + (role.is_active ? "/deactivate" : "/reactivate"),
              })
            }
          >
            {role.is_active ? "Deactivate" : "Reactivate"}
          </button>
        </div>
      )}
      {!editing && <Problem error={change.error} />}
      {change.isSuccess && (
        <span role="status">
          {change.variables.method === "PATCH"
            ? "Job Role renamed."
            : change.variables.path.endsWith("/reactivate")
              ? "Job Role reactivated."
              : "Job Role deactivated."}
        </span>
      )}
    </td>
  );
}

export function JobRoles({ actor }: { actor: Actor }) {
  const roles = useGet<Items<Role>>("/job-roles");
  const create = useChange();
  const hr = actor.system_role === "HR_ADMIN";
  return (
    <>
      <h1>Job roles</h1>
      {hr && (
        <form
          className="panel row bottom"
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            create.mutate({
              path: "/job-roles",
              body: { name: new FormData(form).get("name") },
              done: () => form.reset(),
            });
          }}
        >
          <NameField error={create.error} />
          <button disabled={create.isPending}>Create Job Role</button>
          {create.isSuccess && <span role="status">Job Role created.</span>}
        </form>
      )}
      <Problem error={roles.error} />
      <div className="panel scroll flush">
        <table>
          <caption>Job Roles</caption>
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Status</th>
              {hr && <th scope="col">Actions</th>}
            </tr>
          </thead>
          <tbody>
            {roles.data?.items.map((r) => (
              <tr key={r.id}>
                <td>{r.name}</td>
                <td>
                  <State value={r.is_active ? "ACTIVE" : "INACTIVE"} />
                </td>
                {hr && <RoleActions role={r} />}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
