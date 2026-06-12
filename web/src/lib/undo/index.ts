/** Undo Module */

export * from './undoManager';
export * from './actions/moveUndo';
export * from './actions/ruleUndo';
export * from './actions/subscriptionUndo';
export * from './actions/triageUndo';

export const setupGlobalUndoShortcut = (): (() => void) => {
	return () => {};
};
