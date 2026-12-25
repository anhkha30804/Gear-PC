package com.ecm.catalog.util.builder;

/** A build and why it is offered. Every build of one answer is a different trade-off, never a near copy of another. */
public record BuildProposal(Kind kind, BuildCandidate build) {

    public enum Kind {
        /** The highest score within the budget. */
        RECOMMENDED,
        /** Clearly cheaper for a small loss. */
        CHEAPER,
        /** Several main needs: leans towards the one the recommended build serves least. */
        OTHER_NEED,
        /** One main need: gives up some speed now for a platform that takes newer CPUs later. */
        NEWER_PLATFORM
    }
}
