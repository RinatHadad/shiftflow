import { Link } from "react-router-dom";
export function Privacy() {
  return (
    <main className="paper">
      <Link to="/">← Back</Link>
      <h1>Privacy notice</h1>
      <p>
        ShiftFlow is a scheduling tool for one business location. This notice
        explains what it stores about you, why, who can see it, and what is
        recorded about your actions.
      </p>
      <h2>What ShiftFlow stores about you</h2>
      <p>
        Your name, your work email (used only to log in), a password that is
        stored only as a protected hash, your System Role (Employee, Shift
        Manager or HR Admin), your Job Roles, and whether your account is
        active. For scheduling it also stores your assigned shifts, your
        availability marks, and the handoff offers you make or claim. Failed
        login attempts are kept only to protect your account. Attempts older
        than 15 minutes are deleted at the next failed attempt, and all of them
        are deleted when you log in successfully. Two cookies keep you logged in
        and protect your requests. The session ends after a fixed time (60
        minutes by default).
      </p>
      <p>
        ShiftFlow does not store payroll or bank details, national ID numbers,
        personal phone numbers or location data.
      </p>
      <h2>Why it is stored</h2>
      <p>
        To build weekly schedules, check them against the business's scheduling
        rules, let you offer and claim shifts, and keep a record of important
        decisions.
      </p>
      <h2>Who can see it</h2>
      <div className="scroll">
        <table>
          <caption>Who can see which data</caption>
          <tbody>
            <tr>
              <th>Data</th>
              <th>You</th>
              <th>Other Employees</th>
              <th>Shift Managers</th>
              <th>HR Admins</th>
            </tr>
            <tr>
              <td>Your assigned shifts and weekly hours</td>
              <td>Yes</td>
              <td>No</td>
              <td>Yes</td>
              <td>Yes</td>
            </tr>
            <tr>
              <td>Your availability marks</td>
              <td>Yes</td>
              <td>No</td>
              <td>Yes</td>
              <td>Yes</td>
            </tr>
            <tr>
              <td>Your Job Roles</td>
              <td>Yes</td>
              <td>No</td>
              <td>Yes</td>
              <td>Yes</td>
            </tr>
            <tr>
              <td>Your name</td>
              <td>Yes</td>
              <td>
                Only in a handoff that you made or claimed, after it is claimed
              </td>
              <td>Yes</td>
              <td>Yes</td>
            </tr>
            <tr>
              <td>Your handoff offers and claims</td>
              <td>Yes</td>
              <td>Open offers show the shift only, not who offers it</td>
              <td>Yes</td>
              <td>Yes</td>
            </tr>
            <tr>
              <td>Audit log entries about your actions</td>
              <td>No</td>
              <td>No</td>
              <td>Yes, except policy changes</td>
              <td>Yes</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        No screen shows anyone's work email or contact details to other users.
      </p>
      <h2>What is recorded in the audit log</h2>
      <p>
        The audit log records who did what and when, using user IDs. It records
        schedule publications, automatic schedule locking and completion,
        handoff approvals, rejections, cancellations and expirations, emergency
        overrides together with the written justification, and changes to the
        scheduling policy. It does not record logins, failed logins,
        availability marks, handoff offers or handoff claims. Audit entries
        cannot be edited or deleted in ShiftFlow.
      </p>
      <h2>How long it is kept</h2>
      <p>
        Accounts are never deleted. They are deactivated, so that past schedules
        and audit entries still show who acted. Completed schedules and audit
        entries are kept under the business's internal retention policy.
      </p>
      <h2>Demonstration data</h2>
      <p>
        This installation uses invented names and example.com addresses only. It
        contains no real personal data.
      </p>
      <h2>Not legal advice</h2>
      <p>
        ShiftFlow applies the business's own scheduling policies. It does not
        give legal advice and does not guarantee compliance with any labor or
        privacy law. Ask your HR Admin about your data.
      </p>
      <Link to="/">Back</Link>
    </main>
  );
}
