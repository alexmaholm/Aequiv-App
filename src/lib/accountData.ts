/** Tables with rows keyed by `user_id`. Add a table here when a migration creates one. */
export const USER_DATA_TABLES = ["user_state", "photo_usage", "ai_usage"] as const;

type DeleteClient = {
  from: (table: string) => {
    delete: () => {
      eq: (
        column: string,
        value: string,
      ) => PromiseLike<{ error: { message: string; code?: string | undefined } | null }>;
    };
  };
};

/** Postgres "undefined_table" and PostgREST "table not in schema cache": the migration for that table has not run. */
const MISSING_TABLE = new Set(["42P01", "PGRST205"]);

/** Deletes everything stored about the user. Stops at the first failure so the account is kept and the user can retry. */
export async function deleteUserData(client: DeleteClient, userId: string) {
  for (const table of USER_DATA_TABLES) {
    const { error } = await client.from(table).delete().eq("user_id", userId);
    if (error && MISSING_TABLE.has(error.code ?? "")) continue; // nothing was ever stored there
    if (error) {
      console.error("deleteUserData", table, error.message);
      throw new Error("Kunde inte radera kontot");
    }
  }
}
