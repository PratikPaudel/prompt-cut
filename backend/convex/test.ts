import { v } from "convex/values";
import { mutation, query } from "./_generated/server";

// Simple ping function to test connectivity
export const ping = query({
    args: {},
    handler: async (ctx) => {
        return {
            message: "pong! 🏓",
            timestamp: new Date().toISOString(),
            status: "success"
        };
    },
});

// Test function with parameters
export const echo = query({
    args: {
        message: v.string(),
    },
    handler: async (ctx, { message }) => {
        return {
            original: message,
            echo: `Echo: ${message}`,
            timestamp: new Date().toISOString(),
            status: "success"
        };
    },
});

// Test mutation (writes data)
export const createTestEntry = mutation({
    args: {
        name: v.string(),
        data: v.optional(v.string()),
    },
    handler: async (ctx, { name, data }) => {
        const testId = await ctx.db.insert("test_entries", {
            name,
            data: data || "test data",
            createdAt: new Date().toISOString(),
        });

        return {
            id: testId,
            message: `Test entry created: ${name}`,
            timestamp: new Date().toISOString(),
            status: "success"
        };
    },
});

// Get all test entries
export const getTestEntries = query({
    args: {},
    handler: async (ctx) => {
        const entries = await ctx.db.query("test_entries").collect();
        return {
            entries,
            count: entries.length,
            timestamp: new Date().toISOString(),
            status: "success"
        };
    },
});
