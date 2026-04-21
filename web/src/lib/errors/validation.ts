// Mysa Mail - Form Validation Utilities
// Client-side validation with clear error messages

import type { FieldError, ValidationResult, ValidationRule } from './types';

// ============================================================================
// Validation Rule Builders
// ============================================================================

/** Create a required field rule */
export function required(message: string = 'This field is required'): ValidationRule<unknown> {
	return {
		validate: (value) => {
			if (value === null || value === undefined) return message;
			if (typeof value === 'string' && value.trim() === '') return message;
			if (Array.isArray(value) && value.length === 0) return message;
			return null;
		}
	};
}

/** Create a minimum length rule */
export function minLength(min: number, message?: string): ValidationRule<string> {
	return {
		validate: (value) => {
			if (!value || value.length < min) {
				return message ?? `Must be at least ${min} characters`;
			}
			return null;
		}
	};
}

/** Create a maximum length rule */
export function maxLength(max: number, message?: string): ValidationRule<string> {
	return {
		validate: (value) => {
			if (value && value.length > max) {
				return message ?? `Must be at most ${max} characters`;
			}
			return null;
		}
	};
}

/** Create an email validation rule */
export function email(message: string = 'Please enter a valid email address'): ValidationRule<string> {
	const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
	return {
		validate: (value) => {
			if (!value) return null; // Let required handle empty values
			if (!emailRegex.test(value)) return message;
			return null;
		}
	};
}

/** Create a pattern matching rule */
export function pattern(regex: RegExp, message: string): ValidationRule<string> {
	return {
		validate: (value) => {
			if (!value) return null; // Let required handle empty values
			if (!regex.test(value)) return message;
			return null;
		}
	};
}

/** Create a numeric range rule */
export function range(min: number, max: number, message?: string): ValidationRule<number> {
	return {
		validate: (value) => {
			if (value === null || value === undefined) return null;
			if (value < min || value > max) {
				return message ?? `Must be between ${min} and ${max}`;
			}
			return null;
		}
	};
}

/** Create a minimum value rule */
export function min(minVal: number, message?: string): ValidationRule<number> {
	return {
		validate: (value) => {
			if (value === null || value === undefined) return null;
			if (value < minVal) {
				return message ?? `Must be at least ${minVal}`;
			}
			return null;
		}
	};
}

/** Create a maximum value rule */
export function max(maxVal: number, message?: string): ValidationRule<number> {
	return {
		validate: (value) => {
			if (value === null || value === undefined) return null;
			if (value > maxVal) {
				return message ?? `Must be at most ${maxVal}`;
			}
			return null;
		}
	};
}

/** Create a custom validation rule */
export function custom<T>(
	validator: (value: T) => boolean,
	message: string
): ValidationRule<T> {
	return {
		validate: (value) => {
			if (!validator(value)) return message;
			return null;
		}
	};
}

/** Create a "matches" rule (e.g., for password confirmation) */
export function matches<T>(
	getOtherValue: () => T,
	message: string = 'Values do not match'
): ValidationRule<T> {
	return {
		validate: (value) => {
			if (value !== getOtherValue()) return message;
			return null;
		}
	};
}

/** Create a URL validation rule */
export function url(message: string = 'Please enter a valid URL'): ValidationRule<string> {
	return {
		validate: (value) => {
			if (!value) return null;
			try {
				new URL(value);
				return null;
			} catch {
				return message;
			}
		}
	};
}

// ============================================================================
// Validation Execution
// ============================================================================

/** Schema definition for form validation */
export type ValidationSchema<T> = {
	[K in keyof T]?: ValidationRule<T[K]>[];
};

/** Validate a single field against its rules */
export function validateField<T>(
	field: string,
	value: T,
	rules: ValidationRule<T>[]
): FieldError | null {
	for (const rule of rules) {
		// Check conditional validation
		if (rule.when && !rule.when(value)) {
			continue;
		}

		const error = rule.validate(value);
		if (error) {
			return { field, message: error };
		}
	}
	return null;
}

/** Validate an entire form against a schema */
export function validateForm<T extends Record<string, unknown>>(
	data: T,
	schema: ValidationSchema<T>
): ValidationResult {
	const errors: FieldError[] = [];

	for (const [field, rules] of Object.entries(schema)) {
		if (!rules) continue;

		const value = data[field as keyof T];
		const error = validateField(field, value, rules as ValidationRule<unknown>[]);

		if (error) {
			errors.push(error);
		}
	}

	return {
		valid: errors.length === 0,
		errors
	};
}

// ============================================================================
// Form Helpers
// ============================================================================

/** Get error message for a specific field */
export function getFieldError(errors: FieldError[], field: string): string | null {
	const error = errors.find((e) => e.field === field);
	return error?.message ?? null;
}

/** Check if a specific field has an error */
export function hasFieldError(errors: FieldError[], field: string): boolean {
	return errors.some((e) => e.field === field);
}

/** Focus the first field with an error */
export function focusFirstError(errors: FieldError[]): void {
	if (errors.length === 0) return;

	const firstError = errors[0];
	const element = document.querySelector<HTMLElement>(
		`[name="${firstError.field}"], #${firstError.field}`
	);

	if (element) {
		element.focus();
		element.scrollIntoView({ behavior: 'smooth', block: 'center' });
	}
}

// ============================================================================
// Reactive Validation Helper (for Svelte)
// ============================================================================

/** Create a reactive form state with validation */
export function createFormState<T extends Record<string, unknown>>(
	initialValues: T,
	schema: ValidationSchema<T>
) {
	let values = { ...initialValues };
	let errors: FieldError[] = [];
	let touched: Set<string> = new Set();
	let submitted = false;

	return {
		/** Get current values */
		get values() {
			return values;
		},

		/** Set a field value */
		setValue<K extends keyof T>(field: K, value: T[K]) {
			values = { ...values, [field]: value };
			// Validate on change if field was touched or form was submitted
			if (touched.has(field as string) || submitted) {
				this.validateField(field);
			}
		},

		/** Mark a field as touched (blurred) */
		touch(field: keyof T) {
			touched.add(field as string);
			this.validateField(field);
		},

		/** Validate a single field */
		validateField(field: keyof T) {
			const rules = schema[field];
			if (!rules) return;

			// Remove existing error for this field
			errors = errors.filter((e) => e.field !== field);

			// Validate and add new error if any
			const error = validateField(
				field as string,
				values[field],
				rules as ValidationRule<unknown>[]
			);

			if (error) {
				errors = [...errors, error];
			}
		},

		/** Validate entire form */
		validate(): ValidationResult {
			submitted = true;
			const result = validateForm(values, schema);
			errors = result.errors;
			return result;
		},

		/** Get errors */
		get errors() {
			return errors;
		},

		/** Get error for a specific field */
		getError(field: keyof T): string | null {
			return getFieldError(errors, field as string);
		},

		/** Check if field has error */
		hasError(field: keyof T): boolean {
			return hasFieldError(errors, field as string);
		},

		/** Check if field was touched */
		isTouched(field: keyof T): boolean {
			return touched.has(field as string);
		},

		/** Reset form to initial state */
		reset() {
			values = { ...initialValues };
			errors = [];
			touched = new Set();
			submitted = false;
		},

		/** Check if form is valid */
		get isValid() {
			return errors.length === 0;
		},

		/** Check if form has been submitted */
		get isSubmitted() {
			return submitted;
		}
	};
}
